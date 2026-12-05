#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v67_report.py -- renders results/REPORT_AR_v67.md from v67_shredder.json."""
from __future__ import annotations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
SYS_LABEL = {"v67_shredder": "v67_shredder", "v67_beast": "v67_beast",
             "v67_beast_shielded": "v67_beast_shielded", "v61_turbo": "v61_turbo (مرجع)",
             "fixed2": "Fixed 2x (مرجع)", "fixed3": "Fixed 3x (مرجع)"}
PLAN_LABEL = {"salary": "راتب شهري 100%", "weekly40": "خزنة أسبوعية 40/60",
              "weekly25": "خزنة أسبوعية 25/75", "ramp": "تدبيل ×3 ثم 50%"}


def main():
    o = json.loads((RES / "v67_shredder.json").read_text())
    A = []; w = A.append
    w("# تقرير v67 — فرّامة الأرباح الذكية (Unchained Cognitive Shredder)\n")
    w("القوانين: محرك البطل ‏k1_bi_anchored حرفياً (‏V65/V66 = off)، ‏Zero Butterfly (نفس الصفقات والخروجات وR؛ التحجيم فقط)، ‏MIN_NOTIONAL مفعّل، والمجمّدات الأربعة نظيفة. كل الأرقام من `lab_v67_shredder.py` على كتاب الـ43 شهراً (1,623 صفقة) + كتب OOS/BTC-2022 أُعيد بناؤها من نقاط حفظ المحرك بمقعد كرونولوجي دون إعادة تشغيل المحرك.\n")

    w("\n---\n## 1. تشريح الجلنط المخفي — وتصحيح جنائي لفرضية المهمة\n")
    an = o["anatomy"]
    w("حالة `real_loss_streak` تُحسب سببياً عند الدخول (تزيد بعد صفقة ‏R≤−0.5). عند ‏grade61 الحالي تسقط الصفقة في ‏C=1.0x إذا ‏streak≥1 **أو** ‏risk_pct<0.30 **أو** ‏score≤1.\n")
    w("| الشريحة | n | WR% | PF | صافي 1x $ | R≥5 | R≥10 |\n|---|---:|---:|---:|---:|---:|---:|")
    for nm, s in (("نظيفة streak=0", an["clean_vs_post"]["streak0"]), ("بعد خسارة streak≥1", an["clean_vs_post"]["streak>=1"])):
        w(f"| {nm} | {s['n']} | {s['wr']} | {s['pf']} | {s['net_1x']} | {s['R5']} | {s['R10']} |")
    w("\n**النظيفة حسب عرض الصندوق:**\n")
    w("| risk_pct (streak=0) | n | WR% | PF | صافي 1x $ | R≥5 | R≥10 |\n|---|---:|---:|---:|---:|---:|---:|")
    for k, s in an["clean_by_risk"].items():
        w(f"| {k} | {s['n']} | {s['wr']} | {s['pf']} | {s['net_1x']} | {s['R5']} | {s['R10']} |")
    w("\n**حسب نقاط الإقناع:**\n")
    w("| score | نظيفة n | WR% | PF | صافي $ | R≥5/R≥10 | بعد-خسارة n | WR% | PF | صافي $ | R≥5/R≥10 |\n|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---|")
    for lab in ("0", "1", "2", "3", ">=4"):
        a, b = an["by_score"]["streak0"][lab], an["by_score"]["streak>=1"][lab]
        w(f"| {lab} | {a['n']} | {a['wr']} | {a['pf']} | {a['net_1x']} | {a['R5']}/{a['R10']} | {b['n']} | {b['wr']} | {b['pf']} | {b['net_1x']} | {b['R5']}/{b['R10']} |")
    t = an["trapped_at_1x_clean"]
    w(f"\n**المحبوسة عند 1.0x رغم نظافتها:** {t['n']} صفقة = {t['of_clean_pct']}% من النظيفة (921)، فيها **{t['R5']} ذيلاً ‏R≥5 و{t['R10']} ذيلاً ‏R≥10**، ‏PF مجمّعة {t['pf']} وصافي ‏1x ‏${t['net_1x']}. هذا هو وقود الفرّامة الحقيقي.\n")
    w("⚠️ **تصحيح جنائي إلزامي لفرضية «كل نظيفة ‏PF>2»:** غير صحيح على الشرائح. ‏score=0 نظيفة ‏PF **0.973** (خاسرة، صافي ‏−$1.86)، وشريحة ‏0.20≤risk<0.30 نظيفة ‏PF **1.158** فقط (‏WR 38.5%)، وscore=1 ‏PF 2.417 لكن score=3 نظيفة ‏PF 2.409 (لا 4.13). القوة الحقيقية مركّزة في ‏risk≥0.30 (‏PF 2.846) وscore≥4 (‏WR 67.4% / PF 4.19 ✓). الفرّامة كما صُممت ترفع أيضاً الشرائح الضعيفة عند النظافة — وهذا مخاطرة موثقة يجب مراقبتها ورقياً، لا حقيقة مخفية.\n")

    w("\n---\n## 2. الأنظمة الثلاثة على 43 شهراً ($100) + الفجوات\n")
    w("تعريف: ‏DEF = ‏streak≥1 ‏→ ‏1.0x/1.0% دائماً. عند ‏streak=0: ‏BASE(score≤1) / B(2) / A(3) / A+(≥4). ‏shredder: ‏2.2/3.0/3.8/4.5x (أسقف ‏2.2/2.6/3.0/3.3%). ‏beast: ‏2.5/3.3/4.2/5.0x (أسقف ‏2.5/2.8/3.2/3.5%). ‏shielded = beast + خفض 35% للرافعة والسقف ما دام ‏dd_from_peak>5%. **التصفية 0.0% بنيوياً:** هامش معزول، خسارة الصفقة القصوى مقفولة عند سقف المخاطرة (≤3.5% من الرصيد) بستوب هيكلي يبعد ‏risk_pct (≤~1%) بينما التصفية تحتاج حركة ‏~100/lev% — عشرات الأضعاف أبعد (الديمو الحي سجّل «تصفية بعيدة ×319 عن الستوب»).\n")
    w("| النظام | راتب: جيب $ | خزنة40: جيب/أخير/ثروة $ | DD خزنة% | DD راتب% |\n|---|---:|---|---:|---:|")
    for s in ("v67_shredder", "v67_beast", "v67_beast_shielded", "v61_turbo", "fixed2", "fixed3"):
        sa = o["systems"][s]["salary"]["100"]; wk = o["systems"][s]["weekly40"]["100"]
        w(f"| {SYS_LABEL[s]} | {sa['pocket']} | {wk['pocket']} / {wk['final_active']} / {wk['wealth']} | {wk['maxdd_pct']} | {sa['maxdd_pct']} |")
    w("\n**الفجوات (خطة راتب $100: جيب $ / رصيد أخير $ / ‏DD%):**\n")
    w("| المقطع | n | shredder | beast | shielded | turbo | fixed2 | fixed3 |\n|---|---:|---|---|---|---|---|---|")
    for name, seg in o["segments"].items():
        cells = " | ".join(f"{seg[s]['pocket']} / {seg[s]['final']} / {seg[s]['maxdd_pct']}" for s in
                           ("v67_shredder", "v67_beast", "v67_beast_shielded", "v61_turbo", "fixed2", "fixed3"))
        w(f"| {name} | {seg['n']} | {cells} |")
    w("\nقراءة: الفرّامة تتفوق على turbo في ‏OOS23 ونوفمبر26 وBTC-2022 الربيعي، وتتعادل/تخسر شعرة في نيسان 2024 المتقطع وشتاء ‏FTX — لا انهيار في أي مقطع. لكن ‏DD الراتب يقفز ‏13.2% (turbo) ← ‏20.8/22.5% (shredder/beast)، والفرامل تخفضه إلى ‏15.2% بثمن ثروة أقل. ‏Fixed3x يبقى وحش كاش أعمى (‏DD راتب 26.2%) — الفرّامة لا «تسحقه» بالأرقام الخام؛ ميزتها الوحيدة الصادقة: دفاع ‏1.0x فوري بعد أول خسارة حقيقية بدل البقاء أعمى عند ‏3x أثناء السلاسل.\n")

    w("\n---\n## 3. مصفوفة الحلب القصوى (جيب / رصيد أخير / ثروة $ · ‏DD%)\n")
    for plan in ("salary", "weekly40", "weekly25", "ramp"):
        w(f"\n### {PLAN_LABEL[plan]}\n")
        w("| النظام | $100 | $300 | $500 |\n|---|---|---|---|")
        for s in ("v67_shredder", "v67_beast", "v67_beast_shielded", "v61_turbo", "fixed2", "fixed3"):
            cells = []
            for cap in ("100", "300", "500"):
                r = o["systems"][s][plan][cap]
                cells.append(f"{r['pocket']} / {r['final_active']} / {r['wealth']} · {r['maxdd_pct']}%")
            w(f"| {SYS_LABEL[s]} | " + " | ".join(cells) + " |")
    w("\n**مؤشرات إضافية ($100):**\n")
    w("| النظام/خطة | متوسط شهر PnL $ | متوسط أسبوع PnL $ | أسوأ 4 خسائر متتالية $ (% من الرصيد) | مرفوضة MIN_NOTIONAL |\n|---|---:|---:|---|---:|")
    for s in ("v67_shredder", "v67_beast", "v67_beast_shielded"):
        for plan in ("salary", "weekly40", "weekly25", "ramp"):
            r = o["systems"][s][plan]["100"]
            w(f"| {SYS_LABEL[s]} / {PLAN_LABEL[plan]} | {r['avg_month_pnl']} | {r['avg_week_pnl']} | {r['worst4']} ({r['worst4_pct']}%) | {r['rejected']} |")
    for s in ("v67_shredder", "v67_beast", "v67_beast_shielded"):
        r = o["systems"][s]["weekly40"]["100"]
        w(f"\nمتوسط سحب الجيب الأسبوعي {SYS_LABEL[s]} (خزنة40، $100) حسب السنة: {r['weekly_pocket_by_year']}")
        r = o["systems"][s]["weekly25"]["100"]
        w(f"متوسط سحب الجيب الأسبوعي {SYS_LABEL[s]} (خزنة25، $100) حسب السنة: {r['weekly_pocket_by_year']}")
    w("\n⚠️ تنبيه التراكم الأُسّي (درس v65): أرقام ‏weekly25 وfixed3 العملاقة منحنيات باكتيست مركّبة بلا سقف سيولة؛ السوق لن يمتص أحجاماً متنامية إلى ما لا نهاية. الأرقام الصالحة لقرار مالك: خطط الراتب والخزنة40 عند $100–$500 وDD المرافق لها.\n")

    win = "v67_beast"
    w(f"\n---\n## 4. الفائز بالأرقام الخام: {win} — شهراً بشهر وأسبوعاً بأسبوع\n")
    w("معيار الفوز المعلن: أعلى ثروة خزنة40 على $100 بين الأنظمة الجديدة الثلاثة (beast ‏$23,435.52). **لكنه ليس الافتراضي الحي**: افتراضي المشغّل ‏v67_beast_shielded لأن ‏DD ‏15.0% مقابل ‏20.0% — قرار بقاء قبل قرار ثروة عند الانتقال للورقي.\n")
    for plan in ("salary", "weekly40"):
        w(f"\n### {PLAN_LABEL[plan]} — صافي PnL الشهري قبل السحب ($)\n")
        w("| الشهر | $100 | $300 | $500 |\n|---|---:|---:|---:|")
        months = o["systems"][win][plan]["100"]["monthly_pnl"]
        for m in sorted(months):
            w(f"| {m} | {months[m]} | {o['systems'][win][plan]['300']['monthly_pnl'].get(m, 0)} | {o['systems'][win][plan]['500']['monthly_pnl'].get(m, 0)} |")
    wk = o["systems"][win]["weekly40"]["100"]["weeks"]
    w("\n### أول 24 أسبوعاً (خزنة40 beast على $100)\n")
    w("| الأسبوع | بداية $ | ربح $ | للجيب $ | نهاية $ |\n|---|---:|---:|---:|---:|")
    for r in wk[:24]:
        w(f"| {r['week']} | {r['start']} | {r['pnl']:+.2f} | {r['swept']} | {r['end']} |")
    w("\n### آخر 24 أسبوعاً (خزنة40 beast على $100)\n")
    w("| الأسبوع | بداية $ | ربح $ | للجيب $ | نهاية $ |\n|---|---:|---:|---:|---:|")
    for r in wk[-24:]:
        w(f"| {r['week']} | {r['start']} | {r['pnl']:+.2f} | {r['swept']} | {r['end']} |")

    w("\n---\n## 5. المشغّل الحي v67 والحكم النهائي\n")
    w("`live_paper_runner_v67.py` (ومنسوخ في `نسخة_فيوتشر_فول_اوبشن_v62/` مع تحديث `setup_aws_paper_service.sh` لخدمة ‏trading-paper-v67): أدمغة ‏`--brain v67_beast_shielded` (افتراضي) / `v67_shredder` / `v67_beast` / `v61_turbo`، فرامل القمة 5%/−35% حيّة داخل التدرج، و**Weekly Vault Tracker** يعرض في الداشبورد المثبت وفي أمر **`/vault`** جديد: كم تسحب للجيب وكم يبقى نشطاً عند كل تسوية أسبوع ‏ISO. التحقق: ديمو نوفمبر 2026 **باريتي ‏26/26**، ‏late=0، كاش ‏$147.52 وجيب خزنة ‏$18.94 (دماغ shielded).\n")
    w("**الحكم:** الفرّامة تحسين تحجيم حقيقي لكنه ليس مجانياً: ثروة أعلى من turbo في كل خطة مقابل ‏DD أعلى بوضوح، وشرائحها الضعيفة الموثقة أعلاه (score=0 وrisk الضيق عند النظافة) تُرفَع بالرافعة تبعاً لمواصفة المالك. التوصية الملزمة: ورقي بـ ‏shielded افتراضياً مع مراقبة شرائح ‏BASE أسبوعياً، ولا مال حقيقي قبل تراكم لمسات حية كما في بروتوكول v64. الملفات: `lab_v67_shredder.py` · `lab_v67_report.py` · `results/v67_shredder.json` · `live_paper_runner_v67.py` · `results/forensic_blackbox_v67.json`.\n")
    (RES / "REPORT_AR_v67.md").write_text("\n".join(A), encoding="utf-8")
    print("rendered REPORT_AR_v67.md")


if __name__ == "__main__":
    main()
