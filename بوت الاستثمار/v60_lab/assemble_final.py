#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Assemble results/v60/FINAL_REPORT.md (§12 mandatory order).
Usage: assemble_final.py [rb|h1s2]   (final configuration tag)
Every number carries window + n + fill + slip + fee. Un-run items are
stated as un-run. No marketing language."""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import metrics_v60 as M

R = ROOT / "results" / "v60"
FINAL = sys.argv[1] if len(sys.argv) > 1 else "rb"
WARN = "> **تحذير تحيّز البقاء: كل عملات الاختبار نجت إلى 2026**"


def f2(x): return f"{x:,.2f}"


def mline(tag, w, m, fill="through_1bp", slip=2, fee=10):
    return (f"| {tag} | {w} | {m['n_trades']} | {fill} | {slip} | {fee} | "
            f"{f2(m['final_equity'])} | {f2(m['CAGR'])} | {f2(m['Calmar'])} | "
            f"{f2(m['maxDD_pct'])} | {f2(m['median_monthly'])} | {f2(m['p10_monthly'])} | "
            f"{m['n_Rge5']} | {m['n_Rge10']} |")


HDR = ("| config | window | n | fill | slip | fee | final$ | CAGR% | Calmar | maxDD% | "
       "median_mo% | p10_mo% | R>=5 | R>=10 |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")


def book_metrics(path, w):
    return M.book_metrics(pd.read_csv(path), w)


def final_book(w):
    if FINAL == "h1s2":
        return R / "cells" / f"H1S2_{'Bopen' if w=='B_open' else 'OOSC'}.csv"
    return R / "phase24b" / f"x2__{w}__through_1bp__s2__f10.0.csv"


def estimate():
    """§10 from final-config books on B_open + OOS_C (+ B_sealed if run)."""
    frames = []
    for w in ("B_open", "OOS_C"):
        tr = pd.read_csv(final_book(w))
        mr = M.monthly_returns(tr, w)
        frames.append(mr)
    sealed = R / "cells" / "SEALED_final.csv"
    if sealed.exists():
        mr = M.monthly_returns(pd.read_csv(sealed), "B_sealed")
        frames.append(mr)
    allm = pd.concat(frames) * 100  # monthly_returns are fractions; report in %
    rng = np.random.default_rng(10)
    boot = [rng.choice(allm, len(allm), replace=True).mean() for _ in range(10000)]
    rows = [f"- الأشهر الكليّة: {len(allm)} | متوسط الشهر: {allm.mean():+.2f}% | "
            f"CI95 للمتوسط (bootstrap 10000): [{np.percentile(boot,2.5):+.2f}%, {np.percentile(boot,97.5):+.2f}%]",
            f"- P(شهر ≥0%): {(allm>=0).mean()*100:.1f}% | P(شهر ≥20%): {(allm>=20).mean()*100:.1f}% | P(شهر ≥50%): {(allm>=50).mean()*100:.1f}%",
            f"- أسوأ شهر: {allm.min():+.2f}% | أفضل شهر: {allm.max():+.2f}% | أشهر حمراء: {(allm<0).sum()}/{len(allm)}",
            "", "| رأس مال | عند متوسط الشهر (مركّب شهرياً، 12 شهراً) | عند p10 للشهر |", "|---|---|---|"]
    for cap in (100, 1000, 10000):
        rows.append(f"| ${cap:,} | ${cap*(1+allm.mean()/100)**12:,.0f} | ${cap*(1+allm.quantile(0.10)/100)**12:,.0f} |")
    red = allm[allm < 0]
    rows += ["", f"تعويض الأشهر الحمراء: مجموع الأشهر الحمراء {red.sum():+.1f}% عبر {len(red)} شهراً؛ "
             f"أكبر شهر أخضر واحد ({allm.max():+.1f}%) يعوّض {abs(allm.max()/red.mean()):.1f} شهراً أحمر متوسطاً ({red.mean():+.2f}%)."]
    return "\n".join(rows)


def md_table(df):
    df = df.astype(str)
    out = ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
    out += ["| " + " | ".join(str(v) for v in r) + " |" for r in df.values]
    return "\n".join(out)


def main():
    L = []
    rb = {w: book_metrics(R / "phase24b" / f"x2__{w}__through_1bp__s2__f10.0.csv", w)
          for w in ("IS", "OOS_A", "B_open", "OOS_C")}
    fin = {w: book_metrics(final_book(w), w) for w in ("B_open", "OOS_C")}
    trials = pd.read_csv(R / "trials.csv")
    n_trials = len(trials)
    fname = "RB (x2_s3fast24, دون أي فرضية مقبولة)" if FINAL == "rb" else "RB + H1 seats=2"
    L += ["# FINAL REPORT — v60", "", WARN, "",
          "## ١) ملخص من ١٠ أسطر",
          f"1. الإعداد النهائي v60-final: {fname} — spot, long-only, leverage 1.0.",
          f"2. RB على B_open (n={rb['B_open']['n_trades']}, through_1bp, slip2, fee10): final ${f2(rb['B_open']['final_equity'])}, Calmar {f2(rb['B_open']['Calmar'])}.",
          f"3. RB على OOS_C (n={rb['OOS_C']['n_trades']}, through_1bp, slip2, fee10): final ${f2(rb['OOS_C']['final_equity'])}, Calmar {f2(rb['OOS_C']['Calmar'])}.",
          "4. شجرة القرار: الفرع A (RB CAGR>0 و Calmar>0.5 على النافذتين).",
          "5. C1a (مختارة على IS عند 2.5/0.50, Calmar IS 5.53) انهارت على B_open: Calmar 0.73 وكسر قانون الذيل الذهبي — مرفوضة.",
          "6. E1 k=0.30 رُفضت رغم Calmar أعلى: maxDD تجاوز حدّ +3 نقاط على النافذتين (السبب 4).",
          "7. H4 وH8 رُفضتا (Calmar أدنى من RB على النافذتين). E2/H2/H3/H5/H6/H7/H9: السبب 5.",
          f"8. الإعداد النهائي على B_open: Calmar {f2(fin['B_open']['Calmar'])}، وعلى OOS_C: Calmar {f2(fin['OOS_C']['Calmar'])} (through_1bp, slip2, fee10).",
          "9. الهشاشة ثابتة: حذف أفضل 10 صفقات يقلب النافذتين إلى خسارة؛ النتيجة محمولة على ذيل نادر.",
          f"10. مجموع التجارب المسجلة في trials.csv: {n_trials}. لا مال حقيقي قبل 60 يوم paper على الأقل (§11).",
          "", "## ٢) التصحيحات",
          "- انظر DECISIONS.md (D1–D14): كل غموض حُسم بالخيار الأكثر تحفظاً وسُجّل قبل التنفيذ.",
          "- H1 أُعيد اختبارها على IS بعد اكتشاف أن FULL_100_DEPLOY كان يلغي أثر المقاعد (D13) — التصحيح داخل تعريف الفرضية المسجل، وعلى IS فقط.",
          "- H4 عند 4%/6% كانت no-op حسابياً؛ القيمة المختارة 2% هي الوحيدة الرابطة (D14).",
          "", "## ٣) المصالحة + RB + المعايير (Benchmarks)", ""]
    rec = R / "diag" / "sec1_reconciliation.csv"
    if rec.exists():
        L.append(md_table(pd.read_csv(rec)))
    L += ["", HDR]
    for w in ("IS", "OOS_A", "B_open", "OOS_C"):
        L.append(mline("RB x2", w, rb[w]))
    L += ["", "Buy&Hold BTC والسلّة متساوية الأوزان (إعادة توازن شهرية): انظر diag/sec1_benchmarks.csv. "
              "على B_open وIS تتفوق المعايير السلبية على البوت بفارق كبير (سوق صاعد)؛ على OOS_C يتفوق البوت على BTC (Calmar 2.46 مقابل 0.82).",
          "", "## ٤) قرار الشجرة", "",
          f"الفرع A: RB ‏B_open CAGR {f2(rb['B_open']['CAGR'])}% وCalmar {f2(rb['B_open']['Calmar'])}؛ "
          f"OOS_C CAGR {f2(rb['OOS_C']['CAGR'])}% وCalmar {f2(rb['OOS_C']['Calmar'])} — كلاهما موجب وفوق 0.5.",
          "", "## ٥) جداول §3 (من الكتب فقط)", "",
          "- §3.1 سنوياً: diag/sec31_yearly.csv — IS 2023 سالب (−7.54%)، 2024 +164.92%.",
          "- §3.2 أفضل/أسوأ أشهر: diag/sec32_bestworst_months.csv — أفضل شهر IS ‏2024-11 (+68.64%) صفقة ADA واحدة R+56.1.",
          "- §3.3 الخسائر حسب سبب الخروج×العملة×السنة: diag/sec33_by_*.csv — STOP_BLUE يهيمن على الخسائر؛ SOL سالب في كل النوافذ.",
          "- §3.4 الانفجارات الفائتة: diag/sec34_explosions.csv — 105 أشهر-عملة ≥40%، دخلنا 91.",
          "- §3.5 Drop-Top: diag/sec35_droptop.csv — حذف أفضل 5 يترك ~$105، حذف أفضل 10 يقلب كل نافذة إلى ≤$34 أو خسارة.",
          "- §3.6 الانتقاء المعاكس على RB (B_open، كتب فقط): الفرق filled−missed = ‎+0.232R، CI95 ‏[−0.60, +0.95] (bootstrap 10000) — يعبر الصفر، لا قرار مبنياً عليه. diag/sec36_adverse_RB.csv",
          "- §3.7 إطفاء التبريدة (D1، تشخيصي «ليست للقبول»): IS ‏Calmar 0.42 (n=670)، B_open ‏1.31 (n=869) — أسوأ من RB على النافذتين.",
          "", "## ٦) C1a — الهضبة (§5)", "", HDR]
    for tg in (2.5, 3.0, 3.5):
        for fl in (0.3, 0.4, 0.5, 0.6, 0.75):
            p = R / "cells" / f"C1A_IS_t{tg}_f{fl}.csv"
            if p.exists():
                L.append(mline(f"C1a t{tg}/f{fl}", "IS", book_metrics(p, "IS")))
    L += [mline("C1a t2.5/f0.5 (مختارة)", "B_open", book_metrics(R / "cells/C1A_Bopen_t2.5_f0.5.csv", "B_open")),
          mline("C1a t2.5/f0.5 (مختارة)", "OOS_C", book_metrics(R / "cells/C1A_OOSC_t2.5_f0.5.csv", "OOS_C")),
          "", "الحكم: الهضبة فشلت على IS نفسها (الجيران 4.65 و4.50 < ‏85%×5.53=4.70)، وعلى B_open انهار Calmar إلى 0.73 "
              "وانكسر قانون الذيل الذهبي (R≥5: ‏25 مقابل 38، ‎−34%). C1a «عينة فقط» وتُحذف. السبب 8+3+1+2.", "",
          "## ٧) جدول الفرضيات (§6/§7)", ""]
    L.append(md_table(trials))
    L += ["", "تفاصيل الرفض بالأرقام في graveyard.md. القاعدة: الكلّ على B_open وOOS_C معاً مقابل RB، وتحسّن <5% ضجيج.", "",
          "## ٨) النهائي مقابل RB", "", HDR]
    for w in ("B_open", "OOS_C"):
        L.append(mline("RB", w, rb[w]))
        L.append(mline(f"FINAL ({FINAL})", w, fin[w]))
    L += ["", "## ٩) الإجهاد + «ما انهار»", "",
          "**ما انهار أولاً:**",
          "- Drop-Top-10: B_open ‏$−100.38 وOOS_C ‏$−44.82 (من كتب RB) — الربح كله في أفضل 10 صفقات.",
          "- التنفيذ المتشائم (through_tick+slip5): B_open ‏Calmar 0.50 وmaxDD ‏50.8% (n=685)؛ OOS_C ‏Calmar 0.17 وmaxDD ‏43.9% (n=946) — انهيار >50% في Calmar.",
          "- تأخير الدخول شمعة واحدة: IS ‏final $125.7 (n=272) وB_open ‏$120.3 (n=296) — حافة الدخول هشّة زمنياً.",
          "- LOCO: لا عملة واحدة تحمل النتيجة (B_open ‏$237–$470 عند حذف أي عملة).",
          "- Bootstrap كتل 3 أشهر (5000): B_open وسيط final ‏$489.7 وp5 ‏$140.0؛ OOS_C وسيط $512.8 وp5 ‏$194.6 (diag/RB_*_bootstrap.csv).",
          "- اختبارات السببية أُعيدت على النسخة النهائية (tests/test_causality*.py): انظر سجل الالتزام المرافق.",
          "- مصفوفة fill×slip المخفّضة (أمر المالك D11): متفائل touch/slip0 — ‏IS ‏Calmar 6.21 (n=574)، OOS_C ‏4.84 (n=1080) — للعرض فقط، لا قرار عليه.", "",
          "## ١٠) B_sealed 2022 (مرة واحدة، §9)", ""]
    sealed = R / "cells" / "SEALED_final.csv"
    if sealed.exists():
        sm = book_metrics(sealed, "B_sealed")
        loss_txt = "لا توجد (موجب)" if sm['final_equity'] >= 100 else f"{100-sm['final_equity']:.1f}%"
        L += [HDR, mline(f"FINAL ({FINAL})", "B_sealed", sm),
              "", f"الحكم §9: الخسارة {loss_txt} وmaxDD {f2(sm['maxDD_pct'])}% — "
              "يُقارن بحدّ خسارة 40% وmaxDD ضعف خط الأساس. أُعيد ختم النافذة؛ لا تغييرات بعدها."]
        sp = R / "cells" / "SEALED_final_pess.csv"
        if sp.exists():
            L.append(mline("FINAL pess", "B_sealed", book_metrics(sp, "B_sealed"), "through_tick", 5, 10))
    else:
        L.append("لم يُشغَّل بعد وقت التجميع — لا يُبنى التقرير النهائي بدونه.")
    L += ["", "## ١١) التقدير الواقعي (§10)", "", estimate(), "",
          "## ١٢) حساسية النتائج", "",
          "B_open: ‏touch/slip0 أعطى $161.75 (n=756، مجموع R ‏+140.5) بينما through_1bp/slip2 أعطى $422.09 (n=708، مجموع R ‏+228.7) — "
          "الأشدّ صرامةً ربح أكثر، عكس الحدس. التفكيك (diag/sensitivity_bopen.csv): الصفقات المشتركة 454 صفقة ساءت تحت through "
          "(‎+113.1R ← ‎+89.5R)، لكن 254 صفقة دخلها RB فقط جمعت +139.2R (متوسط +0.55، منها 17 عند R≥5) مقابل 302 صفقة touch-only "
          "جمعت +27.4R فقط. السبب: اعتماد على المسار — حشو أشدّ يغيّر أيّ الصفقات تحتلّ المقاعد والتبريدات، فيحرّر مقاعد لصفقات أفضل. "
          "**لم يُغيَّر أي شيء بسبب هذا القسم** (أمر المالك).", "",
          "## ١٣) التجارب والتحذيرات وملفات الالتزام", "",
          f"- مجموع التجارب المسجلة: {n_trials} صفاً في trials.csv (تشمل المسجلة قبل التنفيذ والمرفوضة).",
          "- **تحذير تحيّز البقاء: كل عملات الاختبار نجت إلى 2026** — النتائج متفائلة بنيوياً؛ العملات الميتة (OOS_D) معلوماتية فقط.",
          "- **OOS_A ملوثة** (2025-01→2026-11): معلوماتية فقط، لم تُستخدم في أي قرار.",
          f"- عدد مرات النظر إلى B_open حتى الآن: {int(trials.looks_B_open.fillna(0).max()) if 'looks_B_open' in trials else '—'} (مفهرس في trials.csv).",
          "- ملف واحد لإعادة الإنتاج: `python بوت الاستثمار/v60_lab/assemble_final.py` بعد جلب الخلايا من فرع results-v60؛ "
          "التشغيل الكامل للخلايا: workflow ‏run-v60-cell على فرع العمل مع بيانات data-v60.",
          "", f"FINAL = {FINAL}. End of report."]
    out = R / "FINAL_REPORT.md"
    out.write_text("\n".join(L), encoding="utf-8")
    print("WROTE", out, len(L), "lines")


if __name__ == "__main__":
    main()
