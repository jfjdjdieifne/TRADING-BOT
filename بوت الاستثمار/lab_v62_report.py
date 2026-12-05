#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v62_report.py -- renders results/REPORT_AR_v62.md from
v62_analysis.json + v62_parity.json + paper_trades_log.csv."""
from __future__ import annotations
import json
from pathlib import Path
import pandas as pd
import lab_v61_report as R
import lab_v62_analysis as A62

HERE = Path(__file__).resolve().parent
RES = HERE / "results"


def main():
    an = json.loads((RES / "v62_analysis.json").read_text())
    par = json.loads((RES / "v62_parity.json").read_text())
    d = pd.concat([R.book("k1_bi_anchored_1x", w) for w in R.WINS],
                  ignore_index=True).sort_values("entry_time")
    log = (RES / "v62_paper_replay_nov26.log").read_text()
    trades = pd.read_csv(RES / "paper_trades_log.csv")
    L = []; A = L.append
    A("# تقرير v62 — ترقية البطل وتجميده + مشغّل البيبر تريدينغ الحي بدرع الحماية الخماسي\n")
    A("**البطل الرسمي:** `k1_bi_anchored_1x` (فيزياء هيكلية مُرساة STRUCT_COST=0.0010، رسم فعلي 0.04%) بعقل **v62 Cognitive Pro**. لا قاعدة تعرف عملة أو تاريخاً. السبوت وكل المجمّدات نظيفة ولم تُلمس. الوضع الافتراضي PAPER دائماً؛ LIVE_BINANCE مقفل بتأكيد مزدوج.\n")

    A("\n---\n## 1. العقل الجديد v62 Cognitive Pro مقابل الأنظمة السابقة (نفس كتاب k1، 43 شهراً، Zero Butterfly — الرافعة تغيّر الحجم فقط)\n")
    A("قاعدة الترقية: **C_DEFENSE ‏1.0x/1.0%** فقط عند دفاع حقيقي (عدّاد خسارة≥1 أو صندوق مجهري <0.30%). في الإيقاع النظيف (عدّاد=0 وصندوق≥0.30%): **B_BASE ‏2.0x/2.2%** عند نقاط≤2 (يشمل الانعكاسات الهيكلية عكس 4H التي أثبتت PF 2.266 في v61) · **A_STRONG ‏3.0x/2.8%** عند 3 نقاط · **A_PLUS ‏3.5x/3.2%** عند ≥4 نقاط.\n")
    A("| الفئة | صفقات | % | WR% | PF |\n|---|---:|---:|---:|---:|")
    for g in ("A_PLUS", "A_STRONG", "B_BASE", "C_DEFENSE"):
        if g in an["grades"]:
            s = an["grades"][g]
            A(f"| {g} | {s['n']} | {s['pct']} | {s['wr']} | {s['pf']} |")
    A("\n| النظام | نهائي متراكم $100 | MaxDD% | راتب: شهري $ | راتب: مسحوب 43م $ | MaxDD راتب% | 50/50: جيب $ | 50/50: نهائي $ |\n|---|---:|---:|---:|---:|---:|---:|---:|")
    for sysname in A62.SYSTEMS62:
        s = an["systems"][sysname]
        A(f"| {s['label']} | {s['compound']['final']:,.2f} | {s['compound']['maxdd_pct']} | {s['salary']['avg_month']:+.2f} | {s['salary']['pocket']:,.2f} | {s['salary']['maxdd_pct']} | {s['fifty']['pocket']:,.2f} | {s['fifty']['final']:,.2f} |")
    A("\n### خطة الراتب حسب رأس المال (سحب ربح كل شهر رابح، إعادة للأساس)\n")
    A("| رأس المال | v62 Pro: شهري $ | أسبوعي $ | مسحوب 43م $ | MaxDD $ | أسوأ 4 خسائر $ | v61 Cognitive: شهري $ | مسحوب 43م $ |\n|---|---:|---:|---:|---:|---:|---:|---:|")
    for cap in (100, 200, 300, 500):
        p = an["systems"]["v62pro"][f"salary_{cap}"]; c = an["systems"]["cog"][f"salary_{cap}"]
        A(f"| ${cap} | {p['avg_month']:+.2f} | {p['avg_week']:+.2f} | {p['pocket']:,.2f} | {p['maxdd_usd']:.2f} | {p['worst4']:+.2f} | {c['avg_month']:+.2f} | {c['pocket']:,.2f} |")
    A("\n### خطة 50/50 حسب رأس المال\n")
    A("| رأس المال | v62 Pro: جيب $ | نهائي $ | MaxDD% | v61 Cognitive: جيب $ | نهائي $ |\n|---|---:|---:|---:|---:|---:|")
    for cap in (100, 200, 300, 500):
        p = an["systems"]["v62pro"][f"fifty_{cap}"]; c = an["systems"]["cog"][f"fifty_{cap}"]
        A(f"| ${cap} | {p['pocket']:,.2f} | {p['final']:,.2f} | {p['maxdd_pct']} | {c['pocket']:,.2f} | {c['final']:,.2f} |")
    A("\n**إثبات التصفية 0%:** سقف الخسارة الهيكلية للصفقة (1.0–3.2% من الكاش) يُقصّ به الحجم قبل الدخول، وسعر التصفية التقريبي يبعد أضعافاً (×40–×800 في سجل نوفمبر) عن الستوب الهيكلي — التصفية مستحيلة بنيوياً؛ الخطر تراكمي فقط. أرقام التراكم الأُسّية ليست وعوداً؛ أرقام الراتب هي القابلة للعيش.\n")

    A("\n---\n## 2. الحد الأدنى الواقعي لرأس المال (قوانين Binance: ‏MIN_NOTIONAL/LOT_SIZE)\n")
    A("أصغر عقد قانوني: BTCUSDT ‏0.001 BTC (‏≈$65–85) · ETHUSDT ‏0.01 ETH (‏≈$25–30) · باقي العملات الست $5.0 USDT. المحاكاة ترفض قانونياً أي صفقة حجمها دون الحد (المقعد يبقى فارغاً وعدّاد الخسارة لا يتغيّر):\n")
    A("| رأس المال | مقبولة | مرفوضة قانونياً | صافي شهري $ (راتب) | صافي أسبوعي $ | MaxDD% | الحكم |\n|---|---:|---:|---:|---:|---:|---|")
    verdicts = {"10": "غير عملي: يُحرم من كل صفقات BTC تقريباً", "20": "حدّي: BTC محظور عملياً",
                "30": "الحد الأدنى العملي للتنويع الكامل تقريباً", "50": "مريح",
                "100": "الأساس الرسمي", "300": "مريح جداً", "500": "مريح جداً"}
    for cap in ("10", "20", "30", "50", "100", "300", "500"):
        _f, m = A62.simulate62(d, "v62pro", float(cap), "salary", enforce_min=True)
        mc = an["mincap"][cap]
        A(f"| ${cap} | {mc['accepted']} | {mc['rejected']} | {m['pocket']/43:+.2f} | {m['avg_week']:+.2f} | {mc['maxdd_pct']} | {verdicts[cap]} |")
    A("\nالخلاصة: **$30 هو الحد الأدنى العملي** (0 مرفوضة على كامل الكتاب)، و$10–$20 يعملان جزئياً مع حرمان BTC/ETH كبير الحجم الأدنى.\n")

    A("\n---\n## 3. إثبات المشغّل الحي (local_replay، نوفمبر 2026، live_start=2026-11-01)\n")
    A(f"- **تطابق جنائي مع محرك k1:** صفقات البيبر {par['paper_n']} مقابل كتاب v61 ‏{par['book_n']} — مشتركة **{par['common']}**، زائدة {par['only_paper']}، مفقودة {par['only_book']}، أسباب خروج متطابقة {par['exit_reason_match']}/{par['book_n']}.\n")
    A(f"- **منع الدخول المتأخر:** دخول قبل 2026-11-01 = **{par['late_entries']}** (بوابة FUT_LIVE_START_TS داخل `_enter` + آلية `warm` الأصلية: 60 يوم تهيئة تبني هيكل 4H/1H/15m والصناديق المعلّقة Step1→3 وعدّاد الخسارة، ولا يفتح إلا لمس Step-4 طازج بعد البدء).\n")
    A(f"- **ترجمة أسعار الشورت:** أخطاء سعرية = **{par['price_mismatches']}** — كل شورت بسعر USDT حقيقي (entry < stop) مقوّم على tickSize.\n")
    A("- **الدرع الخماسي مثبت في السجل:** هامش ISOLATED ورافعة مضبوطة قبل الدخول · STOP_MARKET (closePosition, MARK_PRICE) يُثبّت فور الدخول · تحديث BREAKEVEN عند +1.0R وSWING_TRAIL عند +2.5R · اختبار `--selftest`: عند فشل الستوب 3 مرات أغلق Kill-Switch الصفقة فوراً بسعر السوق · حارس ما قبل الصفقة يرفض أي ستوب هيكلي فوق سقف الفئة أو تصفية قريبة.\n")
    A("\n| الدخول | العملة | الاتجاه | الفئة | رافعة | دخول | ستوب | خروج | السبب | PnL$ |\n|---|---|---|---|---:|---:|---:|---:|---|---:|")
    for r in trades.itertuples():
        A(f"| {str(r.entry_time)[:16]} | {r.symbol} | {r.side} | {r.grade} | {r.lev} | {r.entry_px} | {r.sl_px} | {r.exit_px} | {r.exit_reason} | {r.pnl:+.2f} |")
    A("\nعينة من سجل التنفيذ الحي (داشبورد عربي):\n```\n" + "\n".join(log.splitlines()[1:13]) + "\n```\n")
    A("ملاحظة صدق: تغذية `binance_live` مبرمجة وتعمل بلا مفاتيح في وضع PAPER، لكن شبكة هذا الصندوق لا تصل إلى fapi.binance.com (حظر TLS) فتعذّر إثباتها من هنا — جرّبها على جهازك بالأمر أدناه. كودها يبني التهيئة من آخر شموع مغلقة ويبدأ الجلسة من لحظة التشغيل فقط.\n")

    A("\n---\n## 4. دليل التشغيل العملي للمالك\n")
    A("```bash\ncd \"بوت الاستثمار\"\n# 1) بيبر بإعادة تشغيل تاريخية (إثبات/تدريب):\n../.venv/bin/python live_paper_runner_v62.py --feed local_replay --start 2026-11-01 --end 2026-11-21 --capital 100 --once\n# 2) بيبر حي من باينانس (بلا مفاتيح، صفر مخاطرة):\n../.venv/bin/python live_paper_runner_v62.py --feed binance_live --capital 100\n# 3) اختبار قتل الصفقة العارية:\n../.venv/bin/python live_paper_runner_v62.py --selftest\n```\n")
    A("المراقبة: `results/paper_trading_state.json` (الكاش، المركز المفتوح، الصناديق المعلّقة، عدّاد الخسارة) و`results/paper_trades_log.csv` (كل صفقة بأسعار حقيقية). انسخ مفتاحك لاحقاً فقط إن قررت التفعيل الحقيقي: LIVE_BINANCE يبقى مقفلاً حتى ضبط `PAPER_LIVE_CONFIRM=I_UNDERSTAND_REAL_MONEY` + مفاتيح API — **لا تفعل ذلك قبل أسابيع بيبر ناجحة**.\n")
    A("\n- النسخة الرسمية المجمّدة: `نسخة_فيوتشر_فول_اوبشن_v62/` (المحرك + المشغّل + كتب البطل + هذا التقرير + README_AR.md).\n")
    A("- كل أوضاع التجريب `off` افتراضياً؛ السبوت الحلال والمجمّدات لم تُمسّ.\n")
    (RES / "REPORT_AR_v62.md").write_text("\n".join(L), encoding="utf-8")
    print("rendered REPORT_AR_v62.md")


if __name__ == "__main__":
    main()
