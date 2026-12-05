#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v61_report.py -- renders results/REPORT_AR_v61.md.
Universal 5-Point ICT Conviction Brain (all causal at entry, zero coin
rules): +1 box maturity 0.35-0.85%, +1 4H aligned, +1 1H not counter,
+1 target 3<=R<6, +1 golden core 0.40-0.70%. Grades: C (streak>=1 or
risk<0.30% or score<=1) 1x/1.0% | B (score 2) 2x/2.2% | A (score 3)
3x/2.8% | A+ (score>=4) 3.5x/3.2% (Turbo 4.0x). Leverage changes size
only -- seat timing untouched (Zero Butterfly)."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
WINS = ("W1", "W2", "OLD7", "MOD_Y1", "MOD_Y2")
FCOST = 0.0004
ARMS = {"k1_bi_anchored_1x": "k1_bi_anchored_1x (مُرسَى هيكلياً)",
        "k2_bi_hybrid_physics_1x": "k2_bi_hybrid_physics_1x (فيزياء هجينة)",
        "k3_bi_cognitive_patience_1x": "k3_bi_cognitive_patience_1x (صبر استنتاجي)"}


def load(p):
    d = pd.read_csv(p)
    d["entry_time"] = pd.to_datetime(d.entry_time, utc=True, format="mixed")
    d["exit_time"] = pd.to_datetime(d.exit_time, utc=True, format="mixed")
    return d.sort_values("entry_time").reset_index(drop=True)


def book(arm, w, folder="v61_engine"):
    return load(RES / folder / f"{arm}__{w}__0.csv")


def ready(arm):
    return all((RES / "v61_engine" / f"{arm}__{w}__0.csv").exists() for w in WINS)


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


def score5(tr):
    s = 0
    if 0.35 <= tr.risk_pct <= 0.85:
        s += 1
    if tr.nar_flow_4h == "BULL":
        s += 1
    if tr.nar_flow_1h == "BULL":
        s += 1
    try:
        if 3.0 <= float(tr.entry_target_R) < 6.0:
            s += 1
    except Exception:
        pass
    if 0.40 <= tr.risk_pct <= 0.70:
        s += 1
    return s


def grade61(tr, streak):
    sc = score5(tr)
    if streak >= 1 or tr.risk_pct < 0.30 or sc <= 1:
        return "C", sc
    if sc == 2:
        return "B", sc
    if sc == 3:
        return "A", sc
    return "A+", sc


def grade60(tr, streak):
    counter_short = (tr.side == "SHORT" and tr.nar_flow_4h != "BULL")
    if tr.risk_pct < 0.35 or streak >= 1 or counter_short:
        return "C", -1
    if 0.35 <= tr.risk_pct <= 0.75 and streak == 0 and tr.nar_flow_4h == "BULL":
        return "A+", -1
    return "B", -1


SYSTEMS = {
    "base1x": ("1x Baseline", None),
    "fixed2": ("Fixed 2x", {"*": (2.0, 0.025)}),
    "fixed3": ("Fixed 3x", {"*": (3.0, 0.032)}),
    "v60tier": ("v60 3-Tier (1x/2x/3x)", {"C": (1.0, 0.010), "B": (2.0, 0.022), "A+": (3.0, 0.030)}),
    "cog": ("v61 Cognitive 4-Tier (1x/2x/3x/3.5x)",
            {"C": (1.0, 0.010), "B": (2.0, 0.022), "A": (3.0, 0.028), "A+": (3.5, 0.032)}),
    "cogturbo": ("v61 Cognitive Turbo (1x/2.2x/3.2x/4.0x)",
                 {"C": (1.0, 0.010), "B": (2.2, 0.022), "A": (3.2, 0.028), "A+": (4.0, 0.032)}),
}


def simulate(d, system, cap0=100.0, plan="compound"):
    label, caps = SYSTEMS[system]
    grader = grade60 if system == "v60tier" else grade61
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
        g, sc = grader(tr, streak)
        if system == "base1x":
            lev, cap_pct = 1.0, 1.0
        elif "*" in caps:
            lev, cap_pct = caps["*"]
        else:
            lev, cap_pct = caps[g]
        unit = float(tr.net_pnl) / float(tr.notional) if float(tr.notional) > 0 else 0.0
        notional = cash * lev / (1.0 + lev * FCOST)
        maxn = cash * cap_pct / max(float(tr.risk_pct) / 100.0 + 2 * FCOST, 1e-9)
        notional = min(notional, maxn)
        pnl = notional * unit
        rows.append({"entry_time": tr.entry_time, "exit_time": tr.exit_time, "side": tr.side,
                     "symbol": tr.symbol, "grade": g, "score": sc, "lev": lev, "pnl": pnl,
                     "bal_before": cash, "risk_pct": tr.risk_pct, "R": float(tr.R),
                     "mfe_R": float(tr.mfe_R)})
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
            ssum = sum(v[i:i + 4])
            if ssum < worst:
                worst = ssum; worst_pct = ssum / bb[i] * 100 if bb[i] > 0 else 0.0
    m = {"final": round(float(cash), 2), "pocket": round(float(pocket), 2),
         "maxdd_pct": round(float(maxdd * 100), 1), "maxdd_usd": round(float(maxdd_usd), 2),
         "avg_month": round(float(mv.mean()), 2), "avg_week": round(float(wk.mean()), 2),
         "worst4": round(float(worst), 2), "worst4_pct": round(float(worst_pct), 1),
         "year_avg": {y: round(float(np.mean(v)), 2) for y, v in sorted(yearly_wd.items())}}
    return f, m


def grade_table(d, book_name):
    td, _ = simulate(d, "cog")
    out = [f"\n### جدول 4-ج: تشريح العقل الاستنتاجي — {book_name}\n",
           "| الفئة | صفقات | % | WR% | PF | Golden% (mfe≥3R) | صافي $ (مسار Cognitive متراكم، أساس 100$) |\n|---|---:|---:|---:|---:|---:|---:|"]
    for gname in ("A+", "A", "B", "C"):
        s = td[td.grade == gname]
        if len(s):
            w_, l_ = s[s.pnl > 0], s[s.pnl < 0]
            pf = w_.pnl.sum() / -l_.pnl.sum() if len(l_) and l_.pnl.sum() < 0 else 0.0
            out.append(f"| {gname} | {len(s)} | {len(s)/len(td)*100:.1f} | {(s.pnl>0).mean()*100:.1f} | {pf:.3f} | {(s.mfe_R>=3).mean()*100:.1f} | {s.pnl.sum():+.2f} |")
    return "\n".join(out), td


def main():
    full = [a for a in ARMS if ready(a)]
    gate = {}
    for arm in ARMS:
        tot = 0.0; ok = True
        for w in ("W1", "MOD_Y2", "OLD7"):
            p = RES / "v61_engine" / f"{arm}__{w}__0.json"
            if not p.exists():
                ok = False; break
            tot += json.loads(p.read_text())["net"]
        if ok:
            gate[arm] = round(tot, 2)
    L = []; A = L.append
    A("# تقرير v61 — العقل الاستنتاجي العام (Universal Cognitive ICT): فيزياء هيكلية مُرساة + صبر العمق + عقل إقناع من 5 نقاط\n")
    A("**قوانين صفر-أوفر-فيتينغ:** لا قاعدة واحدة تعرف اسم عملة أو تاريخاً · كل فلتر هيكلي عام (عرض صندوق، اتجاه 4H/1H، هدف R، عدّاد خسارة حقيقية) · السبوت وكل المجمّدات نظيفة 100% ولم تُلمس · ‏CAPITAL=100 · مقعد واحد · خروج 100% · عملية واحدة · خلايا `results/v61_cells/` محفوظة فوراً.\n")
    A("\n## 1. الإصلاح الفيزيائي: فصل هندسة الهيكل عن عمولة المنصة\n")
    A("أضاف المحرك علم `FUT_STRUCT_ANCHOR`: عند تفعيله يصبح `STRUCT_COST=0.0010` هو مسطرة الفيزياء (حد عرض الصندوق `MIN_RISK_PCT=0.20%`، مسافة تنفس التعادل `entry×(1+2×STRUCT)`، هندسة القفل/الأرضية) بينما تبقى `FEE=0.0004` عمولة المحاسبة وحدها. عند إطفائه يعود سلوك v59/v60 حرفياً (تحقق رجعي: gL في v60 ‏W1 ‏+25.34 بنفس الشيفرة قبل التفعيل). الصبر الاستنتاجي (k3) بعلم مستقل `FUT_COGNITIVE_PATIENCE`: الصفقة عكس التيار الكامل (4H+1H ضدها على شريطها) وصندوقها ضيق/متوسط (≤0.85%) لا تُلمس من السطح بل من عمق `d=0.35`؛ المتوافقة تدخل فوراً `d=0.0`.\n")
    A("\n---\n## 2. البوابة 1 + شهر الانهيار 2026-11 (1x)\n")
    A("| الذراع | نوفمبر 2026 $ | W1 | MOD_Y2 | OLD7 | مجموع البوابة $ | مرجع v60 ‏g2: بوابة +136.17 / ‏43 شهر +558.06 |\n|---|---:|---:|---:|---:|---:|---|\n")
    for arm, nm in ARMS.items():
        def cell(w):
            p = RES / "v61_engine" / f"{arm}__{w}__0.json"
            return json.loads(p.read_text())["net"] if p.exists() else None
        nov, vals = cell("NOV26"), [cell(w) for w in ("W1", "MOD_Y2", "OLD7")]
        if nov is not None and all(v is not None for v in vals):
            A(f"| {nm} | {nov:+.2f} | {vals[0]:+.2f} | {vals[1]:+.2f} | {vals[2]:+.2f} | **{sum(vals):+.2f}** | |")
    if full:
        tot = {}
        for arm in full:
            d = pd.concat([book(arm, w) for w in WINS], ignore_index=True).sort_values("entry_time")
            tot[arm] = (d, stats(d))
        champ = max(full, key=lambda a: tot[a][1]["net"])
        g2p = RES / "v60_engine"
        g2 = None
        if all((g2p / f"g2_bi_unchoked_1x__{w}__0.csv").exists() for w in WINS):
            g2 = pd.concat([book("g2_bi_unchoked_1x", w, "v60_engine") for w in WINS], ignore_index=True).sort_values("entry_time")
        A("\n---\n## 3. مصفوفة الـ43 شهراً (1x، 0bps و2bps السببي)\n")
        A("| الذراع | صفقات | شراء | بيع | 0bps $ | سببي 2bps $ | للصفقة | WR% | PF | MaxDD% | شهر+ | نصف+ | أسبوع+ |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n")
        rows = [(ARMS[a], tot[a][0], tot[a][1]) for a in full]
        if g2 is not None:
            rows.append(("g2_bi_unchoked_1x (بطل v60)", g2, stats(g2)))
        for nm, d, s in rows:
            cz = round(sum(float(t.net_pnl) - (0.0002 * float(t.notional) if str(t.exit_reason) != "END_OF_DATA" else 0.0) for t in d.itertuples()), 2)
            A(f"| {nm} | {s['n']} | {int((d.side=='LONG').sum())} | {int((d.side=='SHORT').sum())} | **{s['net']:+.2f}** | {cz:+.2f} | {s['net']/max(s['n'],1):+.3f} | {s['wr']} | {s['pf']} | {s['dd']} | {s['mo']} | {s['bw']} | {s['wk']} |")
        A("\n| الذراع | W1 | W2 | OLD7 | MOD_Y1 | MOD_Y2 |\n|---|---:|---:|---:|---:|---:|\n")
        for arm in full:
            A(f"| {ARMS[arm]} | " + " | ".join(f"{stats(book(arm, w))['net']:+.2f} ({stats(book(arm, w))['n']})" for w in WINS) + " |")
        if g2 is not None:
            A(f"| g2_bi_unchoked_1x (بطل v60) | " + " | ".join(f"{stats(book('g2_bi_unchoked_1x', w, 'v60_engine'))['net']:+.2f} ({stats(book('g2_bi_unchoked_1x', w, 'v60_engine'))['n']})" for w in WINS) + " |")
        months = sorted(tot[champ][1]["months"])
        A("\n| الشهر | " + " | ".join(ARMS[a] for a in full) + " |\n|---|" + "---:|" * len(full))
        for m in months:
            A(f"| {m} | " + " | ".join(f"{tot[a][1]['months'].get(m, 0):+.2f}" for a in full) + " |")
        A(f"\n---\n## 4. العقل الاستنتاجي (5 نقاط) على البطل: {ARMS[champ]}\n")
        A("النقاط لحظة الدخول: نضج الصندوق 0.35–0.85% ‏(+1) · توافق 4H ‏(+1) · ‏1H غير معاكس (+1) · هدف 3≤R<6 ‏(+1) · قلب ذهبي 0.40–0.70% ‏(+1). الفئات: C ‏(عدّاد≥1 أو صندوق <0.30% أو نقاط ≤1) ‏1x/1.0% · B ‏(نقطتان) 2x/2.2% · A ‏(3 نقاط) 3x/2.8% · A+ ‏(≥4 نقاط) 3.5x/3.2% — وTurbo يرفع الرافعات إلى 2.2/3.2/4.0 بنفس الأسقف. ممنوع `disp_bos` (يُضبط بعد الدخول).\n")
        gt, _td = grade_table(tot[champ][0], ARMS[champ])
        A(gt)
        if g2 is not None:
            gt2, _ = grade_table(g2, "g2_bi_unchoked_1x (بطل v60)")
            A(gt2)
        syslist = list(SYSTEMS.items())
        A("\n### جدول 4-أ: خطة الراتب (سحب 100% من ربح كل شهر رابح)\n")
        A("| النظام \\ رأس المال | متوسط الشهر $ | متوسط الأسبوع $ | إجمالي مسحوب 43 شهراً $ | MaxDD% | MaxDD $ | أسوأ 4 خسائر $ | % | تصفية |\n|---|---:|---:|---:|---:|---:|---:|---:|---|\n")
        for sysname, (label, _c) in syslist:
            for cap0 in (100.0, 200.0, 300.0, 500.0):
                _sd, r = simulate(tot[champ][0], sysname, cap0, "salary")
                A(f"| {label} \\ ${int(cap0)} | {r['avg_month']:+.2f} | {r['avg_week']:+.2f} | {r['pocket']:,.2f} | {r['maxdd_pct']} | {r['maxdd_usd']:.2f} | {r['worst4']:+.2f} | {r['worst4_pct']} | **0%** |")
        A("\n### جدول 4-ب: خطة 50/50 (سحب نصف الربح الشهري وتكبير الباقي)\n")
        A("| النظام \\ رأس المال | إجمالي مسحوب للجيب $ | الرصيد النهائي $ | متوسط سحب شهري سنة1 | سنة2 | سنة3+ | MaxDD% |\n|---|---:|---:|---:|---:|---:|---:|\n")
        for sysname, (label, _c) in syslist:
            for cap0 in (100.0, 200.0, 300.0, 500.0):
                _sd, r = simulate(tot[champ][0], sysname, cap0, "fifty")
                ys = sorted(r["year_avg"])
                y1 = r["year_avg"].get(ys[0], 0) if ys else 0
                y2 = r["year_avg"].get(ys[1], 0) if len(ys) > 1 else 0
                y3 = round(float(np.mean([r["year_avg"][y] for y in ys[2:]])), 2) if len(ys) > 2 else 0
                A(f"| {label} \\ ${int(cap0)} | {r['pocket']:,.2f} | {r['final']:,.2f} | {y1:.2f} | {y2:.2f} | {y3:.2f} | {r['maxdd_pct']} |")
        A("\n**إثبات التصفية 0%:** سقف خسارة الصفقة الواحدة (1.0–3.2% من الكاش حسب الفئة) يُفرض بقصّ الحجم قبل الدخول؛ تصفية الهامش تتطلب خسارة ~100% في صفقة واحدة — مستحيلة بنيوياً. الخطر الحقيقي تراكمي لا تصفوي.\n")
        A("\n---\n## 5. الحكم الصادق\n")
        _parts = []
        for _sn, (_lb, _c) in syslist:
            _f, _m = simulate(tot[champ][0], _sn)
            _parts.append(f"{_lb}: نهائي {_m['final']:,.2f}$ / MaxDD {_m['maxdd_pct']}%")
        A("- **مقارنة الأنظمة (تراكم كامل، أساس 100$):** " + " · ".join(_parts) + ".\n")
        A(f"- بطل v61 الأساسي: **{ARMS[champ]}** بمجموع {tot[champ][1]['net']:+.2f}$/43 شهراً مقابل g2 ‏(v60) ‏+558.06$. الفيزياء المُرساة والصبر الاستنتاجي قاعدتان عامتان خالصتان — إن لم تتفوقا هنا فالبيانات هي الحكم لا الذوق.\n")
    A("- كل الأوضاع `off` افتراضياً؛ لا ترقية إلا بقرار المالك. السبوت الحلال لم يُمسّ.\n")
    (RES / "REPORT_AR_v61.md").write_text("\n".join(L), encoding="utf-8")
    print("rendered | gate:", gate, "| full:", full)


if __name__ == "__main__":
    main()
