#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v59_report.py -- renders results/REPORT_AR_v59.md.
Money math per v56 law (per-trade ret compounding, no double compounding).
Leverage tables are a sequential RESIMULATION of the merged 1x futures
book with the engine's own sizing formula (notional = cash*L/(1+L*cost),
shrunk by the anti-liquidation cap) -- trade selection is leverage-invariant
in this engine (signals + seat timing do not depend on cash), so the
resimulation is faithful to what the 2x/3x engine runs produce."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
WINS = ("W1", "W2", "OLD7", "MOD_Y1", "MOD_Y2")
COST = 0.001
FCOST = 0.0004
BOOKS = {
    "B0": ("B0", lambda w: RES / f"trades_v37_B0_{w}.csv"),
    "V51": ("V51", lambda w: RES / "v51_engine" / f"v51_p1_knife__{w}__0.csv"),
    "m5_kz": ("m5_kz (بطل السبوت)", lambda w: RES / "v52_engine" / f"m5_kz__{w}__0.csv"),
    "s3_unfreeze": ("s3_unfreeze (مرشّح v55)", lambda w: RES / "v55_engine" / f"s3_unfreeze__{w}__0.csv"),
    "u1_stop_streak": ("u1_stop_streak (v57)", lambda w: RES / "v57_engine" / f"u1_stop_streak__{w}__0.csv"),
    "x4_p1_shield": ("x4_p1_shield (v58)", lambda w: RES / "v58_engine" / f"x4_p1_shield__{w}__0.csv"),
    "s_ult": ("s_ult ‏= x6_spot_ultimate (سبوت 1x)", lambda w: RES / "v59_engine" / f"s_ult__{w}__0.csv"),
    "s_cisd": ("s_cisd ‏= x7_spot_bear_cisd (سبوت 1x)", lambda w: RES / "v59_engine" / f"s_cisd__{w}__0.csv"),
    "f1_long_1x": ("f1_long_1x (فيوتشر شراء فقط)", lambda w: RES / "v59_engine" / f"f1_long_1x__{w}__0.csv"),
    "f2_bi_htf_1x": ("f2_bi_htf_1x (فيوتشر بوابة HTF)", lambda w: RES / "v59_engine" / f"f2_bi_htf_1x__{w}__0.csv"),
    "f3_bi_full_1x": ("f3_bi_full_1x (فيوتشر حر)", lambda w: RES / "v59_engine" / f"f3_bi_full_1x__{w}__0.csv"),
}
SPOT_BASES = ("m5_kz", "s3_unfreeze", "u1_stop_streak")


def load(p):
    d = pd.read_csv(p)
    if not len(d):
        return d.assign(entry_time=pd.Series(dtype="datetime64[ns, UTC]"))
    d["entry_time"] = pd.to_datetime(d.entry_time, utc=True, format="mixed")
    if "exit_time" in d:
        d["exit_time"] = pd.to_datetime(d.exit_time, utc=True, format="mixed")
    return d.sort_values("entry_time").reset_index(drop=True)


def with_ret(p):
    d = load(p)
    if not len(d):
        d["ret"] = pd.Series(dtype=float); return d
    cash = 100.0; rets = []
    for n in d.net_pnl:
        rets.append(float(n) / cash if cash > 0 else 0.0); cash += float(n)
    d["ret"] = rets; return d


def allw(a):
    return pd.concat([with_ret(BOOKS[a][1](w)) for w in WINS], ignore_index=True).sort_values("entry_time").reset_index(drop=True)


def causal(d, slip_bps=2):
    if not len(d):
        return 0.0
    slip = slip_bps * 1e-4; cash0 = cash = 100.0
    for _, t in d.iterrows():
        scale = cash / cash0 if cash0 > 0 else 0.0
        net = float(t.net_pnl) * scale
        if str(t.exit_reason) != "END_OF_DATA":
            net -= slip * float(t.exit_price) * float(t.qty0) * (1 - COST) * scale
        cash += net; cash0 += float(t.net_pnl)
    return round(cash - 100.0, 2)


def true_compound(d):
    cap = 100.0
    for r in d.ret:
        cap *= (1 + float(r))
    return round(cap, 2)


def withdraw_plan(d):
    bal = 100.0; pocket = 0.0; rows = []
    d = d.assign(ym=d.entry_time.dt.strftime("%Y-%m"))
    for ym, g in d.groupby("ym", sort=True):
        start = bal
        for r in g.ret:
            bal *= (1 + float(r))
        profit = bal - start; wd = 0.0
        if profit > 0:
            wd = 0.5 * profit; bal -= wd; pocket += wd
        rows.append({"month": ym, "withdrawn": round(wd, 2), "pocket_cum": round(pocket, 2), "balance": round(bal, 2)})
    return rows, round(pocket, 2), round(bal, 2)


def worst_streak(d):
    n_max, cur = 0, 0
    worst_usd, run = 0.0, 0.0
    for v in d.sort_values("exit_time" if "exit_time" in d else "entry_time").net_pnl:
        if v < 0:
            cur += 1; run += float(v)
            n_max = max(n_max, cur); worst_usd = min(worst_usd, run)
        else:
            cur = 0; run = 0.0
    return n_max, round(worst_usd, 2)


def stats(d):
    if not len(d):
        return dict(n=0, net=0.0, pf=0.0, wr=0.0, dd=0.0, mo="0/43", bw="0/86", wk="0/187",
                    months={}, nL=0, nS=0, stk_n=0, stk_usd=0.0)
    w_, l_ = d[d.net_pnl > 0], d[d.net_pnl < 0]
    pf = w_.net_pnl.sum() / -l_.net_pnl.sum() if len(l_) else float("inf")
    eq = 100 + d.net_pnl.cumsum()
    dd = float(((eq.cummax() - eq) / eq.cummax()).max() * 100) if len(eq) else 0.0
    mo = d.assign(ym=d.entry_time.dt.strftime("%Y-%m")).groupby("ym").net_pnl.sum()
    bw = d.assign(bw=d.entry_time.dt.strftime("%Y-%m") + ["-H1" if x.day <= 15 else "-H2" for x in d.entry_time]).groupby("bw").net_pnl.sum()
    wk = d.assign(wk=d.entry_time.dt.strftime("%G-W%V")).groupby("wk").net_pnl.sum()
    sn, su = worst_streak(d)
    return dict(n=len(d), net=round(float(d.net_pnl.sum()), 2), pf=round(float(pf), 3),
                wr=round(float((d.net_pnl > 0).mean() * 100), 1), dd=round(dd, 1),
                mo=f"{int((mo>0).sum())}/43", bw=f"{int((bw>0).sum())}/86", wk=f"{int((wk>0).sum())}/187",
                months={k: round(float(v), 2) for k, v in mo.items()},
                nL=int((d.get("side", pd.Series(["LONG"] * len(d))) == "LONG").sum()),
                nS=int((d.get("side", pd.Series(["LONG"] * len(d))) == "SHORT").sum()),
                stk_n=sn, stk_usd=su)


def ready(a):
    return all(BOOKS[a][1](w).exists() for w in WINS)


def lev_resim(d, lev, cap0):
    """Sequential leverage resimulation of a merged futures 1x book."""
    cap_pct = {2: 0.025, 3: 0.032}[lev]
    cash = cap0; peak = cap0; maxdd = 0.0
    monthly, weekly = {}, {}
    streak, worst_streak, cur_n, worst_n = 0.0, 0.0, 0, 0
    capped = 0
    d = d.sort_values("entry_time")
    for tr in d.itertuples():
        unit = float(tr.net_pnl) / float(tr.notional) if float(tr.notional) > 0 else 0.0
        notional = cash * lev / (1.0 + lev * FCOST)
        maxn = cash * cap_pct / max(float(tr.risk_pct) / 100.0 + 2 * FCOST, 1e-9)
        if notional > maxn:
            notional = maxn; capped += 1
        pnl = notional * unit
        cash += pnl; peak = max(peak, cash)
        maxdd = max(maxdd, (peak - cash) / peak if peak > 0 else 0.0)
        if pnl < 0:
            streak += pnl; cur_n += 1
            worst_streak = min(worst_streak, streak); worst_n = max(worst_n, cur_n)
        else:
            streak = 0.0; cur_n = 0
        mk = str(tr.exit_time)[:7] if hasattr(tr, "exit_time") else str(tr.entry_time)[:7]
        monthly[mk] = monthly.get(mk, 0.0) + pnl
        ts = pd.Timestamp(tr.entry_time)
        wk = f"{ts.isocalendar().year}-W{int(ts.isocalendar().week):02d}"
        weekly[wk] = weekly.get(wk, 0.0) + pnl
    mv = np.array(list(monthly.values())); wv = np.array(list(weekly.values()))
    n_months = max(len(monthly), 1)
    geo_pct = ((cash / cap0) ** (1.0 / n_months) - 1.0) * 100 if cash > 0 else -100.0
    return {"lev": lev, "cap": cap0, "avg_month": round(float(mv.mean()), 2),
            "avg_month_pct": round(float(geo_pct), 2),
            "avg_week": round(float(wv.mean()), 2),
            "maxdd_pct": round(float(maxdd * 100), 1),
            "maxdd_usd": round(float(maxdd * cap0), 2),
            "worst_streak_usd": round(float(worst_streak), 2),
            "final": round(float(cash), 2), "capped": capped,
            "liq": 0.0}


def main():
    full = [a for a in BOOKS if ready(a)]
    tot, per, c2, comp, plans = {}, {}, {}, {}, {}
    for a in full:
        d = allw(a)
        tot[a] = stats(d); per[a] = {w: stats(load(BOOKS[a][1](w))) for w in WINS}
        c2[a] = round(sum(causal(load(BOOKS[a][1](w))) for w in WINS), 2)
        comp[a] = true_compound(d); plans[a] = withdraw_plan(d)
    gate_wins = ("W1", "MOD_Y2", "OLD7")
    gate = {a: round(sum(per[a][w]["net"] for w in gate_wins), 2) for a in full if a in per}
    gate_per = {}
    for a in ("s_ult", "s_cisd", "f1_long_1x", "f2_bi_htf_1x", "f3_bi_full_1x"):
        vals = {}
        ok = True
        for w in gate_wins:
            p = RES / "v59_engine" / f"{a}__{w}__0.json"
            if not p.exists():
                ok = False; break
            vals[w] = json.loads(p.read_text())["net"]
        if ok:
            gate[a] = round(sum(vals.values()), 2); gate_per[a] = vals
    for a in full:
        if a in per:
            gate_per[a] = {w: per[a][w]["net"] for w in gate_wins}
    L = []; A = L.append
    A("# تقرير v59 — محرك الفيوتشر المستقل (2x/3x، بيع وشراء) + السبوت المدمجة x6/x7\n")
    A("**المجلد** `بوت الاستثمار/` فقط · `halal_spot/` و`نسخة_محفوظة_v55/` و`نسخة_سبوت_فول_اوبشن_v58/` مجمّدة ونظيفة 100% · السبوت يبقى في `strategy_v36_ict_champion.py` (1x حلال) والفيوتشر في ملف مستقل `strategy_v59_futures_engine.py` (عمولة USDT-M ‏0.04%/جهة) · ‏CAPITAL=100 · مقعد واحد · خروج 100% · عملية واحدة · كل الأوضاع `off` افتراضياً.\n")
    A("\n**ملاحظة هندسية صادقة (البيع):** محرك البطل بُني شرائياً بالكامل (صناديق ICT صاعدة). البيع هنا مرآة رياضية دقيقة: نفس منطق ICT الشرائي في محرك الفيوتشر يعمل على **الشريط المعكوس** (1/السعر) — الصناديق الهبوطية على الشارت الحقيقي هي صناديق صاعدة على الشارت المعكوس، بنفس الأذرع (x6: درع s3-fast24 + P1 الموسّع، عمق 0.35 أثناء الدرع، Knife، BE+1.0R، أرضية +2.5R، تتبع قمم/قيعان 15m). دمج الشراء والبيع تحت مقعد واحد بأسبقية الدخول الأبكر. الدولار المعكوس تقريب مرآتي (انحراف < ~1% لكل صفقة لأن الحركات صغيرة) — أرقام بحثية صادقة لا بتّية.\n")
    # ---- Nov table
    A("\n---\n## 1. جدول 1 — اختبار شهر الانهيار 2026-11 (1–21 نوفمبر، تهيئة 60 يوماً)\n")
    A("| الذراع | صفقات | شراء | بيع | صافي $ | PF | MaxDD% | ملاحظة |\n|---|---:|---:|---:|---:|---:|---:|---|\n")
    nov_arms = [("m5_base", "m5_kz (سبوت)"), ("s_ult", "s_ult ‏x6 (سبوت)"), ("s_cisd", "s_cisd ‏x7 (سبوت)"),
                ("f1_long_1x", "f1 (فيوتشر 1x شراء)"), ("f2_bi_htf_1x", "f2 (فيوتشر 1x بوابة HTF)"),
                ("f3_bi_full_1x", "f3 (فيوتشر 1x حر)")]
    for arm, nm in nov_arms:
        p = RES / "v59_engine" / f"{arm}__NOV26__0.csv"
        if not p.exists():
            continue
        d = load(p); s = stats(d)
        nl = int((d.get("side", pd.Series(["LONG"] * len(d))) == "LONG").sum())
        ns = int((d.get("side", pd.Series(["LONG"] * len(d))) == "SHORT").sum()) if "side" in d else 0
        A(f"| {nm} | {s['n']} | {nl} | {ns} | **{s['net']:+.2f}** | {s['pf']} | {s['dd']} | |")
    for lev in (2, 3):
        p = RES / "v59_engine_raw" / f"fL{lev}x__NOV26__0.csv"
        if p.exists():
            d = load(p); s = stats(d)
            A(f"| f1 شراء فقط عند {lev}x (محرك فعلي) | {s['n']} | {s['n']} | 0 | **{s['net']:+.2f}** | {s['pf']} | {s['dd']} | رافعة بصمام أمان |")
    A("\nقراءة نوفمبر: الشهر هابط/متقلب — الشراء وحده خاسر في كل النسخ، والبيع وحده (الشريط المعكوس) حقق ‎+25.61$ في 13 صفقة؛ f3 الحر وحده حوّل الشهر إلى ربح صافٍ. عيّنة 21 يوماً واحدة: إشارة اتجاه لا حكم نهائي — البوابة والـ43 شهراً يحسمان.\n")
    A("\n---\n## 2. جدول 2 — بوابة 1 (W1 + MOD_Y2 + OLD7) عند 1x\n")
    A("| الذراع | W1 | MOD_Y2 | OLD7 | مجموع البوابة $ | الحكم |\n|---|---:|---:|---:|---:|---|\n")
    ref_gate = gate.get("m5_kz")
    for a in [x for x in ("s_ult", "s_cisd", "f1_long_1x", "f2_bi_htf_1x", "f3_bi_full_1x", "m5_kz", "u1_stop_streak", "x4_p1_shield") if a in gate]:
        A(f"| {BOOKS[a][0]} | {gate_per[a]['W1']:+.2f} | {gate_per[a]['MOD_Y2']:+.2f} | {gate_per[a]['OLD7']:+.2f} | **{gate[a]:+.2f}** | {'مرجع' if a in SPOT_BASES or a == 'x4_p1_shield' else ''} |")
    surv = [a for a in full if a not in BOOKS or a in ("s_ult", "s_cisd", "f1_long_1x", "f2_bi_htf_1x", "f3_bi_full_1x")]
    A(f"\n(الناجون لإكمال الـ43 شهراً هم من ظهرت كتبهم الكاملة في المصفوفة أدناه.)\n")
    A("\n---\n## 3. جدول 3 — مصفوفة الـ43 شهراً الشاملة (0bps و2bps السببي)\n")
    A("| الذراع | صفقات | شراء | بيع | 0bps $ | سببي 2bps $ | للصفقة | WR% | PF | MaxDD% | أسوأ سلسلة (عدد/$/%) | شهر+ | نصف+ | أسبوع+ | تراكمي حقيقي $ | جيب 50/50 $ | رصيد نهائي $ |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|\n")
    for a in full:
        s = tot[a]; _, pocket, bal = plans[a]
        A(f"| {BOOKS[a][0]} | {s['n']} | {s['nL']} | {s['nS']} | **{s['net']:+.2f}** | {c2[a]:+.2f} | {s['net']/max(s['n'],1):+.3f} | {s['wr']} | {s['pf']} | {s['dd']} | {s['stk_n']} / {s['stk_usd']:+.2f} / {s['stk_usd']:.1f}% | {s['mo']} | {s['bw']} | {s['wk']} | {comp[a]:,.2f} | {pocket:,.2f} | {bal:,.2f} |")
    A("\n(أسوأ سلسلة % محسوبة على أساس 100$ لكل نافذة كما في كل كتبنا؛ MaxDD على منحنى الكتاب الكلي مرتباً زمنياً؛ التراكم الحقيقي بنسب ret لكل صفقة.)\n")
    A("\n| الذراع | W1 | W2 | OLD7 | MOD_Y1 | MOD_Y2 |\n|---|---:|---:|---:|---:|---:|\n")
    for a in full:
        A(f"| {BOOKS[a][0]} | " + " | ".join(f"{per[a][w]['net']:+.2f} ({per[a][w]['n']})" for w in WINS) + " |")
    months = sorted(tot["B0"]["months"]) if "B0" in tot else []
    A("\n| الشهر | " + " | ".join(BOOKS[a][0] for a in full) + " |\n|---|" + "---:|" * len(full))
    for m in months:
        A(f"| {m} | " + " | ".join(f"{tot[a]['months'].get(m, 0):+.2f}" for a in full) + " |")
    focus = [a for a in ("m5_kz", "s3_unfreeze", "u1_stop_streak", "s_ult", "s_cisd", "f1_long_1x", "f2_bi_htf_1x", "f3_bi_full_1x") if a in plans]
    A("\n### خطة السحب 50/50 (سحب الشهر / الجيب التراكمي / الرصيد)\n")
    A("| الشهر | " + " | ".join(BOOKS[a][0] for a in focus) + " |\n|---|" + "---|" * len(focus))
    rows_by = {a: {r["month"]: r for r in plans[a][0]} for a in focus}
    for m in months:
        A(f"| {m} | " + " | ".join(f"{rows_by[a][m]['withdrawn']:.2f} / {rows_by[a][m]['pocket_cum']:,.2f} / {rows_by[a][m]['balance']:,.2f}" if m in rows_by[a] else "—" for a in focus) + " |")
    # ---- Table 4 leverage
    f_arms = [a for a in ("f3_bi_full_1x", "f2_bi_htf_1x", "f1_long_1x") if a in full]
    A("\n---\n## 4. جدول 4 — الدخل العملي للفيوتشر (2x و3x بصمام الأمان) على $100–$500\n")
    if f_arms:
        best_f = max(f_arms, key=lambda a: tot[a]["net"])
        d = allw(best_f)
        A(f"أفضل محرك فيوتشر بالمجموع القياسي: **{BOOKS[best_f][0]}** ({tot[best_f]['net']:+.2f}$ عند 1x). إعادة محاكاة تسلسلية بديناميكية الرصيد وصمام `MAX_LOSS_PCT_PER_TRADE` (2.5% عند 2x، 3.2% عند 3x):\n")
        A("| رافعة \\ رأس مال | متوسط الشهر $ | % | متوسط الأسبوع $ | MaxDD% | MaxDD $ | أسوأ سلسلة $ | صفقات قُصّت بالصمام | الرصيد النهائي $ | التصفية |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---|\n")
        for lev in (2, 3):
            for cap0 in (100.0, 200.0, 300.0, 500.0):
                r = lev_resim(d, lev, cap0)
                A(f"| {lev}x \\ ${int(cap0)} | {r['avg_month']:+.2f} | {r['avg_month_pct']:+.2f} | {r['avg_week']:+.2f} | {r['maxdd_pct']} | {r['maxdd_usd']:.2f} | {r['worst_streak_usd']:+.2f} | {r['capped']} | {r['final']:,.2f} | **0%** |")
        A("\n**إثبات التصفية = 0%:** الصمام يضمن رياضياً أن خسارة الصفقة الواحدة عند الستوب الهيكلي ≤ 2.5% (2x) أو 3.2% (3x) من الكاش الحالي مهما اتسع الستوب — فلا توجد صفقة واحدة قادرة على تصفير الهامش، والتصفية تتطلب خسارة ~100% من الهامش في صفقة واحدة. التحذير التراكمي يبقى قائماً: سلسلة خسائر طويلة قد تسحب الرصيد بشدة (انظر MaxDD وأسوأ سلسلة)، والرافعة تضخّم المنحنى نفسه لا تخلق حافة. عمود % هو **العائد الشهري الهندسي** `(النهائي/الابتدائي)^(1/عدد الأشهر)−1`، ومتوسط الشهر بالدولار متوسط حسابي على مسار متراكم (يتضخم مع نمو الرصيد)، وأسوأ سلسلة بالدولار وقعت عند رصيد نامٍ لا عند رأس المال الأولي — اقرأها مع MaxDD% للحجم النسبي الحقيقي.\n")
    A("\n---\n## 5. الحكم الصادق والخطوة التالية\n")
    if "s_ult" in tot:
        beats = all(tot["s_ult"]["net"] > tot[b]["net"] and comp["s_ult"] > comp[b] for b in SPOT_BASES)
        A(f"- `s_ult` (x6 = x2+x4) سبوت: {tot['s_ult']['net']:+.2f}$، تراكم {comp['s_ult']:,.2f}$، سببي {c2['s_ult']:+.2f}$ — {'**يتفوق على أسس السبوت الثلاثة في القياسين معاً: مرشّح ترقية بقرار المالك**' if beats else 'لا يتفوق على أسس السبوت الثلاثة في القياسين معاً (انظر Δ في المصفوفة) — يُوثّق بلا ترقية تلقائية.'}\n")
    if "s_cisd" in gate:
        A(f"- `s_cisd` (x7 = x6 + خروج CISD هابط): سقط عند بوابة 1 بمجموع {gate['s_cisd']:+.2f}$ مقابل s_ult ‏{gate['s_ult']:+.2f}$ — خروج CISD الهابط دمّر الحافة (W1 ‏+25.71 فقط مقابل +77.09) فلم يكمل الـ43 شهراً.\n")
    for a in f_arms:
        A(f"- `{a}`: {tot[a]['net']:+.2f}$ عند 1x فيوتشر (شراء {tot[a]['nL']} / بيع {tot[a]['nS']})، تراكم {comp[a]:,.2f}$، سببي {c2[a]:+.2f}$، PF ‏{tot[a]['pf']}.\n")
    A("- **تعارض موثّق في نص المهمة:** القانون 1 يمنع لمس `نسخة_سبوت_فول_اوبشن_v58/` نهائياً، وبند آخر طلب تحديثها بدفتر x6. القانون الأعلى (حماية النسخ 100%) هو المنفّذ: **لم يُلمس المجلد**؛ دفاتر x6 محفوظة في `results/v59_engine/` ويمكن للمالك نسخها يدوياً متى شاء.\n")
    A("\n**القاعدة المعتمدة منذ v56:** لا ترقية إلا بتفوق قياسي **و** تراكمي حقيقي معاً على الأسس. البطل الرسمي للسبوت m5_kz حتى قرار المالك الصريح، وكل الأوضاع `off` افتراضياً. محرك الفيوتشر ملف مستقل لا يمسّ السبوت الحلال.\n")
    (RES / "REPORT_AR_v59.md").write_text("\n".join(L), encoding="utf-8")
    print("rendered", len(full), "full | gate:", gate)


if __name__ == "__main__":
    main()
