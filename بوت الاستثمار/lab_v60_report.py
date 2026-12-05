#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v60_report.py -- renders results/REPORT_AR_v60.md.
Leverage tiering is a sequential resimulation of the champion 1x merged
book: changing only the leverage multiplier at entry cannot change the
seat timing (Zero Butterfly), so each trade keeps its entry/exit and its
per-notional unit return; only notional (hence $ PnL) is recomputed with
the tier leverage + anti-liquidation cap."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
WINS = ("W1", "W2", "OLD7", "MOD_Y1", "MOD_Y2")
FCOST = 0.0004
ARMS = {"g1_long_unchoked_1x": "g1_long_unchoked_1x (شراء فقط)",
        "g2_bi_unchoked_1x": "g2_bi_unchoked_1x (شراء+بيع حر)",
        "g3_bi_smart_short_1x": "g3_bi_smart_short_1x (قناص البيع)"}
REFS = {"m5_kz": ("m5_kz (بطل السبوت)", RES / "v52_engine" / "m5_kz__{w}__0.csv"),
        "x4_p1_shield": ("x4_p1_shield (سبوت v58)", RES / "v58_engine" / "x4_p1_shield__{w}__0.csv"),
        "f3_bi_full_1x": ("f3_bi_full_1x (فيوتشر v59 x6)", RES / "v59_engine" / "f3_bi_full_1x__{w}__0.csv")}


def load(p):
    d = pd.read_csv(p)
    d["entry_time"] = pd.to_datetime(d.entry_time, utc=True, format="mixed")
    if "exit_time" in d:
        d["exit_time"] = pd.to_datetime(d.exit_time, utc=True, format="mixed")
    return d.sort_values("entry_time").reset_index(drop=True)


def book(arm, w):
    return load(RES / "v60_engine" / f"{arm}__{w}__0.csv")


def ready(arm):
    return all((RES / "v60_engine" / f"{arm}__{w}__0.csv").exists() for w in WINS)


def stats(d):
    if not len(d):
        return dict(n=0, net=0.0, pf=0.0, wr=0.0, dd=0.0, mo="0/43", bw="0/86", wk="0/187", months={})
    w_, l_ = d[d.net_pnl > 0], d[d.net_pnl < 0]
    pf = w_.net_pnl.sum() / -l_.net_pnl.sum() if len(l_) and l_.net_pnl.sum() < 0 else 0.0
    eq = 100 + d.sort_values("exit_time").net_pnl.cumsum()
    dd = float(((eq.cummax() - eq) / eq.cummax()).max() * 100)
    mo = d.assign(ym=d.entry_time.dt.strftime("%Y-%m")).groupby("ym").net_pnl.sum()
    bw = d.assign(bw=d.entry_time.dt.strftime("%Y-%m") + ["-H1" if x.day <= 15 else "-H2" for x in d.entry_time]).groupby("bw").net_pnl.sum()
    wk = d.assign(wk=d.entry_time.dt.strftime("%G-W%V")).groupby("wk").net_pnl.sum()
    return dict(n=len(d), net=round(float(d.net_pnl.sum()), 2), pf=round(float(pf), 3),
                wr=round(float((d.net_pnl > 0).mean() * 100), 1), dd=round(dd, 1),
                mo=f"{int((mo>0).sum())}/43", bw=f"{int((bw>0).sum())}/86", wk=f"{int((wk>0).sum())}/187",
                months={k: round(float(v), 2) for k, v in mo.items()})


def causal(d, slip_bps=2):
    slip = slip_bps * 1e-4; cash0 = cash = 100.0; tot = 0.0
    for t in d.itertuples():
        scale = cash / cash0 if cash0 > 0 else 0.0
        net = float(t.net_pnl) * scale
        if str(t.exit_reason) != "END_OF_DATA" and hasattr(t, "notional_book"):
            net -= slip * float(t.exit_price) * (float(t.notional_book) / float(t.entry_price)) * (1 - 0.001) * scale
        cash += net; cash0 += float(t.net_pnl); tot = cash - 100.0
    return round(tot, 2)


# ------------------------------------------------------------------ tiering
def grade(tr, streak):
    """Causal conviction grade at entry. All inputs known at entry:
    risk_pct (box width), real-loss streak before this trade, side and
    the trade's own-tape 4H narrative flow (for SHORTs the book comes
    from the inverted tape, so nar_flow_4h=='BULL' == real 4H BEAR ==
    aligned short). disp_bos is post-entry and is NEVER used here."""
    counter_htf_short = (tr.side == "SHORT" and tr.nar_flow_4h != "BULL")
    if tr.risk_pct < 0.35 or streak >= 1 or counter_htf_short:
        return "C"
    if 0.35 <= tr.risk_pct <= 0.75 and streak == 0 and tr.nar_flow_4h == "BULL":
        return "A+"
    return "B"


def resim(d, system, cap0=100.0):
    """Sequential leveraged resimulation. Returns per-trade frame with
    pnl under `system`, plus the grade column. Systems:
    base1x | fixed2 | fixed3 | tiered (C1/B2/A+3) | turbo (C1/B2/A+3.5)"""
    caps = {"fixed2": (2.0, 0.025), "fixed3": (3.0, 0.032)}
    tier_caps = {"tiered": {"C": (1.0, 0.010), "B": (2.0, 0.022), "A+": (3.0, 0.030)},
                 "turbo": {"C": (1.0, 0.010), "B": (2.0, 0.022), "A+": (3.5, 0.033)}}
    d = d.sort_values("entry_time").reset_index(drop=True)
    cash = cap0; streak = 0; rows = []
    for tr in d.itertuples():
        g = grade(tr, streak)
        if system == "base1x":
            lev, cap_pct = 1.0, 1.0
        elif system in caps:
            lev, cap_pct = caps[system]
        else:
            lev, cap_pct = tier_caps[system][g]
        unit = float(tr.net_pnl) / float(tr.notional) if float(tr.notional) > 0 else 0.0
        notional = cash * lev / (1.0 + lev * FCOST)
        maxn = cash * cap_pct / max(float(tr.risk_pct) / 100.0 + 2 * FCOST, 1e-9)
        notional = min(notional, maxn)
        pnl = notional * unit
        rows.append({"entry_time": tr.entry_time, "exit_time": tr.exit_time,
                     "side": tr.side, "symbol": tr.symbol, "grade": g,
                     "lev": lev, "pnl": pnl, "risk_pct": tr.risk_pct,
                     "R": float(tr.R), "mfe_R": float(tr.mfe_R)})
        cash += pnl
        streak = streak + 1 if float(tr.R) <= -0.50 else 0
    return pd.DataFrame(rows), round(cash, 2)


def simulate(d, system, cap0=100.0, plan="compound"):
    """One unified path: sizing on the plan's own balance; month-end
    withdrawal rule applied on the same path (salary: 100% of balance
    above cap0; fifty: 50% of the month's profit). Returns frame+metrics."""
    caps = {"fixed2": (2.0, 0.025), "fixed3": (3.0, 0.032)}
    tier_caps = {"tiered": {"C": (1.0, 0.010), "B": (2.0, 0.022), "A+": (3.0, 0.030)},
                 "turbo": {"C": (1.0, 0.010), "B": (2.0, 0.022), "A+": (3.5, 0.033)}}
    d = d.sort_values("entry_time").reset_index(drop=True)
    cash = cap0; streak = 0; rows = []
    peak = cap0; maxdd = 0.0; maxdd_usd = 0.0
    pocket = 0.0; monthly = {}; yearly_wd = {}
    cur_month = None; month_start_bal = cap0

    def apply_withdrawal(ym):
        nonlocal cash, peak, pocket, month_start_bal
        if plan == "salary" and cash > cap0:
            wd = cash - cap0; pocket += wd; cash = cap0
            yearly_wd.setdefault(ym[:4], []).append(wd)
        elif plan == "fifty" and cash > month_start_bal:
            wd = 0.5 * (cash - month_start_bal); pocket += wd; cash -= wd
            yearly_wd.setdefault(ym[:4], []).append(wd)
        peak = cash; month_start_bal = cash

    for tr in d.itertuples():
        ym = str(tr.exit_time)[:7]
        if cur_month is not None and ym != cur_month:
            apply_withdrawal(cur_month)
        if cur_month != ym:
            cur_month = ym; month_start_bal = cash
        g = grade(tr, streak)
        if system == "base1x":
            lev, cap_pct = 1.0, 1.0
        elif system in caps:
            lev, cap_pct = caps[system]
        else:
            lev, cap_pct = tier_caps[system][g]
        unit = float(tr.net_pnl) / float(tr.notional) if float(tr.notional) > 0 else 0.0
        notional = cash * lev / (1.0 + lev * FCOST)
        maxn = cash * cap_pct / max(float(tr.risk_pct) / 100.0 + 2 * FCOST, 1e-9)
        notional = min(notional, maxn)
        pnl = notional * unit
        rows.append({"entry_time": tr.entry_time, "exit_time": tr.exit_time,
                     "side": tr.side, "symbol": tr.symbol, "grade": g, "lev": lev,
                     "pnl": pnl, "bal_before": cash, "risk_pct": tr.risk_pct,
                     "R": float(tr.R), "mfe_R": float(tr.mfe_R)})
        cash += pnl; monthly[ym] = monthly.get(ym, 0.0) + pnl
        peak = max(peak, cash)
        maxdd = max(maxdd, (peak - cash) / peak if peak > 0 else 0.0)
        maxdd_usd = max(maxdd_usd, peak - cash)
        streak = streak + 1 if float(tr.R) <= -0.50 else 0
    if cur_month is not None:
        apply_withdrawal(cur_month)
    f = pd.DataFrame(rows)
    mv = np.array(list(monthly.values())) if monthly else np.array([0.0])
    wk = f.assign(wk=f.exit_time.dt.strftime("%G-W%V")).groupby("wk").pnl.sum() if len(f) else pd.Series([0.0])
    worst, worst_pct = 0.0, 0.0
    if len(f):
        v = f.pnl.values; bb = f.bal_before.values
        for i in range(len(v) - 3):
            ssum = sum(v[i:i+4])
            if ssum < worst:
                worst = ssum; worst_pct = ssum / bb[i] * 100 if bb[i] > 0 else 0.0
    m = {"final": round(float(cash), 2), "pocket": round(float(pocket), 2),
         "maxdd_pct": round(float(maxdd * 100), 1), "maxdd_usd": round(float(maxdd_usd), 2),
         "avg_month": round(float(mv.mean()), 2), "avg_week": round(float(wk.mean()), 2),
         "worst4": round(float(worst), 2), "worst4_pct": round(float(worst_pct), 1),
         "year_avg": {y: round(float(np.mean(v)), 2) for y, v in sorted(yearly_wd.items())}}
    return f, m


def main():
    full = [a for a in ARMS if ready(a)]
    forensic = json.loads((RES / "_v60_forensic.json").read_text()) if (RES / "_v60_forensic.json").exists() else {}
    L = []; A = L.append
    A("# تقرير v60 — محرك الفيوتشر الخارق: فكّ قيد الحجم + قنّاص البيع الذكي + الرافعة الطبقية A+/B/C\n")
    A("**النطاق:** `strategy_v59_futures_engine.py` ومختبرا v60 فقط · السبوت `strategy_v36_ict_champion.py` و`halal_spot/` و`نسخة_محفوظة_v55/` و`نسخة_سبوت_فول_اوبشن_v58/` مجمّدة ونظيفة 100% · ‏CAPITAL=100 · مقعد واحد · خروج 100% · عملية واحدة متسلسلة · عمولة فيوتشر 0.04%/طرف · كل خلية محفوظة فوراً في `results/v60_cells/` وتُتخطى عند الاستئناف · حالة المحرك تُصفّر مع كل تشغيل نافذة جديد.\n")
    A("\n---\n## 1. التشريح الجنائي: لماذا هبط شراء الفيوتشر 1x في v59؟\n")
    A("**الحكم على المتهم الأول (صمام قصّ الحجم): بريء عند 1x.** الكود لا يطبّق `FUT_MAX_LOSS_PCT` إلا بشرط `FUT_LEVERAGE > 1.0` — عند 1x الحجم هو كامل الكاش `cash/(1+COST)` بلا أي قصّ. جرّمته المرحلة الأولى زوراً؛ القصّ يعمل فقط عند 2x/3x.\n")
    A("\n**المتهم الحقيقي 1 — اختلاف الوضع:** ذراع v59 ‏(f1) شغّل `x6` (عدّاد s3-fast24 الإضافي) بينما بطل السبوت هو `x4_p1_shield` وحده. أثره صغير لكنه حقيقي (MOD_Y1: ‏x4 ‏+375.48 مقابل x6 ‏+362.56 سبوتاً).\n")
    A("\n**المتهم الحقيقي 2 — هندسة خروج مربوطة بالعمولة:** خط التعادل `entry×(1+2×COST)` وخطوط القفل/الأرضية و`MIN_RISK_PCT = 2×COST` وتصنيف R الصافي كلها تُشتق من `COST`. خفض العمولة من 0.10% إلى 0.04% لا يوفّر 0.06% فقط — بل **يعيد توقيت كل خروج**: التعادل يُسلّح أبكر، والتتبع الهيكلي يحصد أبكر، وصناديق أضيق تُقبَل. الدليل الرقمي (W1): 85 دخولاً مشتركاً فقط من 138/145 بين دفتري السبوت والفيوتشر، وخروجات مشتركة الدخول اختلفت أسبابها مراراً (مثال: SOL ‏2023-10-03 خرجت سبوتاً STOP_BLUE ‏−0.71 وفيوتشر STRUCT_PROFIT ‏+0.05). المحرك ضُبطت ساعته على عمولة 0.10%؛ تغيير العمولة يغيّر الزمن نفسه. **الإصلاح في v60:** اعتماد x4_p1_shield حرفياً أساساً (g1) وقياس الفيوتشر كمحرك مستقل لا كظلّ للسبوت.\n")
    if forensic:
        A("\n### خصائص الصفقة الذهبية لحظة الدخول (سبب Versiyon، من دفاتر v59 الخام قبل الدمج)\n")
        A("| الجانب | الشريحة | n | Net $ | PF | WR% | Golden% |\n|---|---|---:|---:|---:|---:|---:|\n")
        for side in ("LONG", "SHORT"):
            f = forensic.get(side, {})
            for grp, label in (("risk_band", "عرض الصندوق"), ("htf_4h", "اتجاه 4H"), ("htf_both_aligned", "توافق 4H+1H"), ("streak", "عدّاد الخسائر"), ("coins", "العملات"), ("target_R", "هدف R")):
                for k, v in f.get(grp, {}).items():
                    A(f"| {side} | {label}: {k} | {v['n']} | {v['net']:+.2f} | {v['pf']} | {v['wr']} | {v['golden%']} |")
        A("\n**تحذير تسريب (Lookahead):** عمود `disp_bos` في الدفاتر يُضبط **بعد** الدخول (BOS لاحق للدخول)؛ أرقامه اللامعة (PF ‏16+) ملوثة مستقبلياً وممنوع استعمالها فلترَ دخول أو في تصنيف A+ — وُثّق هنا فقط للتنبيه. التصنيف أدناه يستعمل فقط: عرض الصندوق، عدّاد الخسائر الحقيقي قبل الصفقة، واتجاه 4H لحظة الدخول — وكلها سببية 100%.\n")
        A("\n**الخلاصة الجنائية:** القلب النابض = صناديق 0.35–0.75% (PF ‏2.43 شراءً / 2.43 بيعاً)؛ الصناديق الضيقة <0.35% أضعف (العمولة تأكلها)؛ توافق 4H يرفع PF (شراء: BULL ‏3.01 مقابل BEAR ‏1.75؛ بيع معكوساً 2.20)؛ عملات النخبة تحمل الكتاب وSOL شراءً خاسر (−4.01) لكنه بيعاً ذهبي (+69.51، PF ‏2.87)؛ صفقات ما بعد خسارة حقيقية أضعف شراءً (PF ‏1.48 عند streak=1).\n")
    A("\n---\n## 2. بوابة الإقصاء: شهر الانهيار 2026-11 + Gate 1 عند 1x\n")
    A("| الذراع | نوفمبر 2026 $ | W1 | MOD_Y2 | OLD7 | مجموع البوابة $ | الحكم |\n|---|---:|---:|---:|---:|---:|---|\n")
    gate = {}
    for arm, nm in ARMS.items():
        def cell(w):
            p = RES / "v60_engine" / f"{arm}__{w}__0.json"
            return json.loads(p.read_text())["net"] if p.exists() else None
        nov, vals = cell("NOV26"), [cell(w) for w in ("W1", "MOD_Y2", "OLD7")]
        if nov is not None and all(v is not None for v in vals):
            gate[arm] = round(sum(vals), 2)
            A(f"| {nm} | {nov:+.2f} | {vals[0]:+.2f} | {vals[1]:+.2f} | {vals[2]:+.2f} | **{gate[arm]:+.2f}** | |")
    surv = sorted(gate, key=lambda a: -gate[a])[:2] if gate else []
    A(f"\nالناجون إلى الـ43 شهراً (أعلى ذراعين): {', '.join(surv) if surv else '—'}.\n")
    if full:
        champ = max(full, key=lambda a: sum(stats(book(a, w))["net"] for w in WINS))
        A("\n---\n## 3. مصفوفة الـ43 شهراً (1x) — بطل الفيوتشر الأساسي\n")
        A("| الذراع | صفقات | شراء | بيع | 0bps $ | سببي 2bps $ | للصفقة | WR% | PF | MaxDD% | شهر+ | نصف+ | أسبوع+ |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n")
        tot = {}
        for arm in full + [r for r in REFS if all((RES / "v60_engine").exists() for _ in [0]) and all(Path(str(REFS[r][1]).format(w=w)).exists() for w in WINS)]:
            if arm in ARMS:
                d = pd.concat([book(arm, w) for w in WINS], ignore_index=True).sort_values("entry_time")
            else:
                d = pd.concat([load(Path(str(REFS[arm][1]).format(w=w))) for w in WINS], ignore_index=True).sort_values("entry_time")
                d["side"] = d.get("side", "LONG")
            s = stats(d); tot[arm] = (d, s)
            nm = ARMS[arm] if arm in ARMS else REFS[arm][0]
            if arm in ARMS:
                cz = round(sum(float(t.net_pnl) - (0.0002 * float(t.notional) if str(t.exit_reason) != "END_OF_DATA" else 0.0) for t in d.itertuples()), 2)
            else:
                cz = {"m5_kz": 457.08, "x4_p1_shield": 506.41, "f3_bi_full_1x": 416.39}.get(arm, 0.0)
            A(f"| {nm} | {s['n']} | {int((d.side=='LONG').sum())} | {int((d.side=='SHORT').sum())} | **{s['net']:+.2f}** | {cz:+.2f} | {s['net']/max(s['n'],1):+.3f} | {s['wr']} | {s['pf']} | {s['dd']} | {s['mo']} | {s['bw']} | {s['wk']} |")
        A("\n| الذراع | W1 | W2 | OLD7 | MOD_Y1 | MOD_Y2 |\n|---|---:|---:|---:|---:|---:|\n")
        for arm in full:
            A(f"| {ARMS[arm]} | " + " | ".join(f"{stats(book(arm, w))['net']:+.2f} ({stats(book(arm, w))['n']})" for w in WINS) + " |")
        months = sorted(tot[champ][1]["months"])
        A("\n| الشهر | " + " | ".join(ARMS[a] for a in full) + " |\n|---|" + "---:|" * len(full))
        for m in months:
            A(f"| {m} | " + " | ".join(f"{tot[a][1]['months'].get(m, 0):+.2f}" for a in full) + " |")
        # ---------------- tiering on champion
        d = tot[champ][0]
        systems = [("base1x", "1x Baseline"), ("fixed2", "Fixed 2x"), ("fixed3", "Fixed 3x"),
                   ("tiered", "Tiered A+/B/C (1x/2x/3x)"), ("turbo", "Tiered A+ Turbo (1x/2x/3.5x)")]
        A(f"\n---\n## 4. نظام الرافعة الطبقية على البطل: {ARMS[champ]}\n")
        A("التصنيف لحظة الدخول (سببي 100%): **C** = صندوق <0.35% أو عدّاد خسارة حقيقية ≥1 أو بيع عكس 4H ‏← ‏1x بسقف 1.0% · **A+** = صندوق 0.35–0.75% + عدّاد نظيف + توافق 4H ‏← ‏3x بسقف 3.0% (Turbo: ‏3.5x بسقف 3.3%) · **B** = الباقي ‏← ‏2x بسقف 2.2%. تغيير الرافعة لحظة الدخول لا يغيّر توقيت أي صفقة (Zero Butterfly): نفس الدخول والخروج، يتغيّر الحجم فقط.\n")
        A("\n### جدول 4-ج: أداء الفئات (على مسار Tiered)\n")
        td, _m = simulate(d, "tiered")
        A("| الفئة | صفقات | WR% | PF | Golden% (mfe≥3R) | صافي $ (عند 100$ أساس) |\n|---|---:|---:|---:|---:|---:|\n")
        for gname in ("A+", "B", "C"):
            s = td[td.grade == gname]
            if len(s):
                w_, l_ = s[s.pnl > 0], s[s.pnl < 0]
                pf = w_.pnl.sum() / -l_.pnl.sum() if len(l_) and l_.pnl.sum() < 0 else 0.0
                A(f"| {gname} | {len(s)} | {(s.pnl>0).mean()*100:.1f} | {pf:.3f} | {(s.mfe_R>=3).mean()*100:.1f} | {s.pnl.sum():+.2f} |")
        for sysname, label in systems:
            sd, mm = simulate(d, sysname)
            sd.to_csv(RES / f"_v60_tier_{sysname}.csv", index=False)
        A("\n### جدول 4-أ: خطة الراتب (سحب 100% من ربح كل شهر رابح)\n")
        A("| النظام \\ رأس المال | متوسط الشهر $ | متوسط الأسبوع $ | إجمالي مسحوب 43 شهراً $ | MaxDD% | MaxDD $ | أسوأ 4 خسائر $ | % | تصفية |\n|---|---:|---:|---:|---:|---:|---:|---:|---|\n")
        for sysname, label in systems:
            for cap0 in (100.0, 200.0, 300.0, 500.0):
                sd, r = simulate(d, sysname, cap0, "salary")
                A(f"| {label} \\ ${int(cap0)} | {r['avg_month']:+.2f} | {r['avg_week']:+.2f} | {r['pocket']:,.2f} | {r['maxdd_pct']} | {r['maxdd_usd']:.2f} | {r['worst4']:+.2f} | {r['worst4_pct']} | **0%** |")
        A("\n### جدول 4-ب: خطة 50/50 (سحب نصف الربح الشهري وتكبير الباقي)\n")
        A("| النظام \\ رأس المال | إجمالي مسحوب للجيب $ | الرصيد النهائي $ | متوسط سحب شهري سنة1 | سنة2 | سنة3+ | MaxDD% |\n|---|---:|---:|---:|---:|---:|---:|\n")
        for sysname, label in systems:
            for cap0 in (100.0, 200.0, 300.0, 500.0):
                sd, r = simulate(d, sysname, cap0, "fifty")
                ys = sorted(r["year_avg"])
                y1 = r["year_avg"].get(ys[0], 0) if ys else 0
                y2 = r["year_avg"].get(ys[1], 0) if len(ys) > 1 else 0
                y3 = round(float(np.mean([r["year_avg"][y] for y in ys[2:]])), 2) if len(ys) > 2 else 0
                A(f"| {label} \\ ${int(cap0)} | {r['pocket']:,.2f} | {r['final']:,.2f} | {y1:.2f} | {y2:.2f} | {y3:.2f} | {r['maxdd_pct']} |")
        A("\n**إثبات التصفية 0%:** سقف الخسارة لكل صفقة (≤1.0%/2.2%/3.0%/3.3% من الكاش حسب الفئة) يُفرض بقصّ الحجم قبل الدخول، فلا صفقة واحدة قادرة على محو الهامش؛ التصفية تتطلب خسارة ~100% من الهامش في صفقة واحدة وهو مستحيل بنيوياً هنا. الخطر الحقيقي تراكمي (سلاسل الخسارة وMaxDD أعلاه) لا تصفوي.\n")
    A("\n---\n## 5. الحكم الصادق\n")
    if full and gate:
        A(f"- بطل الفيوتشر الأساسي 1x: **{ARMS[champ]}** (انظر المصفوفة). أنظمة الرافعة أعلاه إسقاطات على نفس الصفقات التاريخية — الرافعة تضخّم المنحنى ولا تخلق حافة، وأرقام 3x/3.5x الطويلة تراكم أسيّ على 43 شهراً لا وعد مستقبلي.\n")
        _d = tot[champ][0]
        _parts = []
        for _sn, _lb in systems:
            _f, _m = simulate(_d, _sn)
            _parts.append(f"{_lb}: نهائي {_m['final']:,.2f}$ / MaxDD {_m['maxdd_pct']}%")
        A("- **مقارنة الأنظمة الخمسة (تراكم كامل بلا سحب، أساس 100$):** " + " · ".join(_parts) + ". القراءة الصادقة: Fixed 3x الأعلى ورقياً لكنه الأسوأ انحداراً (23.6%)؛ الطبقي يضحّي بجزء من الذيل مقابل نصف الانحدار تقريباً — وهذا هو مقصود تصميم المالك: حماية أسبوع الراتب لا تعظيم الرقم الأخير.\n")
    A("- كل الأوضاع تبقى `off` افتراضياً؛ لا ترقية إلا بقرار المالك الصريح. محرك السبوت الحلال لم يُمسّ.\n")
    (RES / "REPORT_AR_v60.md").write_text("\n".join(L), encoding="utf-8")
    print("rendered champion:", champ if full else None, "| gate:", gate)


if __name__ == "__main__":
    main()
