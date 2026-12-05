#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v69_report.py -- renders results/REPORT_AR_v69.md."""
from __future__ import annotations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
ALL = ["v69_sniper", "v69_sniper_turbo", "v69_sniper_shielded", "v69_shadow_sniper",
       "v68_sniper", "v68_sniper_turbo", "v68_sniper_shielded", "v67_beast", "v61_turbo", "fixed2", "fixed3"]
PL = {"salary": "راتب شهري 100%", "weekly40": "خزنة أسبوعية 40/60",
      "weekly25": "خزنة أسبوعية 25/75", "ramp": "تدبيل ×3 ثم 50%"}


def main():
    o = json.loads((RES / "v69_sniper.json").read_text())
    A = []; w = A.append
    w("# تقرير v69 — القانون الهيكلي الرتيب (Monotonic Structural Law)\n")
    w("**حفظ v68:** الوسم ‏`v68_golden_milestone` على ‏`af79f31` + نسخة معزولة في ‏`بوت الاستثمار/archive_v68_golden/` (المختبر والمشغّل والتقرير وJSON). لم يُعدَّل أي ملف ‏v68 في هذه المهمة. المحرك الأصلي ‏k1_bi_anchored والمجمّدات الأربعة لم تُلمس؛ ‏Zero Butterfly كامل (‏streak يتحدث من ‏R الأصلي حتى للمرفوضة/الظلية).\n")
    w("ملاحظة منهجية: مراجع v68 أُعيد تشغيلها داخل محاكي v69 (حيث يتحدث streak أيضاً بعد رفض ‏MIN_NOTIONAL كما تفرض مواصفة v69)، لذلك قد تختلف أرقامها بعُشر‑نقطة عن تقرير v68 (مثال: ‏v68_sniper راتب ‏$1,622.32 هنا مقابل ‏$1,622.82) — المقارنة الداخلية هنا هي العادلة.\n")

    w("\n---\n## 1. فئات القانون الرتيب على الكتاب (1x، سببياً عند الدخول)\n")
    w("| الفئة | n | WR% | PF | صافي 1x $ | R≥5 | R≥10 |\n|---|---:|---:|---:|---:|---:|---:|")
    for c, s in o["classes"].items():
        w(f"| {c} | {s['n']} | {s['wr']} | {s['pf']} | {s['net_1x']} | {s['R5']} | {s['R10']} |")
    w("\nالمفاجأتان الجنائيتان: ‏**COIL_SNIPER (ضيق/تقييم≥2/بعد ستوب): ‏n=63، ‏PF 9.747، ‏+$111.38 عند 1x** — أقوى خلية في الكتاب كله، وكانت محبوسة عند 1.0x. وبالمقابل ‏POST_STOP_WEAK مجمّعةً ليست نزيفاً (‏PF 1.936، ‏+$82.83) رغم أن خلاياها المفردة (wide1/st1 ‏0.54، wide2/st≥2 ‏0.37) خاسرة — التجميع يخفي التباين، والقانون الرتيب يضحي بها كلها بوعي. وZERO ‏(score=0): ‏n=322، ‏PF 1.039 فقط — ضوضاء شبه ميتة تُخفَّض إلى ‏0.75x لا تُلغى.\n")

    w("\n---\n## 2. المقاييس الإلزامية لكل نظام (راتب $100 ما لم يُذكر)\n")
    w("| النظام | منفذة | ظل | مرفوضة | Executed WR% | شهور رابحة | Max Lose Streak | أسوأ4 $ (%) | DD راتب% | DD خزنة40% | راتب جيب $ | خزنة40 ثروة $ |\n|---|---:|---:|---:|---:|---|---:|---|---:|---:|---:|---:|")
    for s in ALL:
        sa = o["systems"][s]["salary"]["100"]; wk = o["systems"][s]["weekly40"]["100"]
        w(f"| {s} | {sa['executed']} | {sa['shadow']} | {sa['rejected']} | {sa['executed_wr']} | {sa['profitable_months']} ({sa['profitable_months_pct']}%) | {sa['max_lose_streak']} | {sa['worst4']} ({sa['worst4_pct']}%) | {sa['maxdd_pct']} | {wk['maxdd_pct']} | {sa['pocket']} | {wk['wealth']} |")

    w("\n---\n## 3. مواجهة v68 ↔ v69 وجهاً لوجه\n")
    def gp(sysname, *keys):
        g = o["systems"][sysname]["salary"]["100"]["grade_pnl"]
        return round(sum(g.get(k, 0.0) for k in keys), 2)
    w(f"- **الذهب محفوظ؟** ‏v69_sniper: ‏A ‏${gp('v69_sniper', 'A')} + ‏A_PLUS ‏${gp('v69_sniper', 'A_PLUS')} = ‏${gp('v69_sniper', 'A', 'A_PLUS')} مقابل ‏v68_sniper: ‏A+A+ = ‏${gp('v68_sniper', 'A', 'A+')} (نسبة الحفظ ≈ ‏{round(gp('v69_sniper', 'A', 'A_PLUS') / max(gp('v68_sniper', 'A', 'A+'), 0.01) * 100, 1)}% — ليست 100% حرفياً لأن مسار الرصيد الشهري يغيّر أحجام الصفقات اللاحقة، لكن لا قصّ بنيوي: نفس الفئات بنفس الروافع القصوى).\n")
    w(f"- **DD:** راتب ‏v69_shielded ‏{o['systems']['v69_sniper_shielded']['salary']['100']['maxdd_pct']}% مقابل ‏v68_shielded ‏{o['systems']['v68_sniper_shielded']['salary']['100']['maxdd_pct']}% (الفرامل المتدرجة 4%/8% كسرت ‏~1.7 نقطة)؛ وغير المدرعة بقيت ‏22–25% كما هي — القانون الرتيب وحده لا يكسر DD.\n")
    w(f"- **أسوأ سلسلة:** كل الأنظمة ‏7 خسائر (الأصلية من المحرك)؛ ‏v69_shielded سجّلت 8 وshadow ‏9 في التسلسل المنفذ (إزالة/تخفيض صفقات كاسرة للسلسلة يطيل التسلسل المنفذ ظاهرياً — أثر محاسبي موثق لا تدهور اقتصادي: أسوأ4 للظل ‏{o['systems']['v69_shadow_sniper']['salary']['100']['worst4']}$ هي الأصغر دولاراً).\n")
    w("- **المقاطع العرضية (راتب: جيب/أخير/DD%):**\n")
    w("| المقطع | v69_sniper | v69_shielded | v69_shadow | v68_shielded | v61_turbo |\n|---|---|---|---|---|---|")
    for name, seg in o["segments"].items():
        cells = " | ".join(f"{seg[s]['pocket']}/{seg[s]['final']}/{seg[s]['maxdd_pct']}" for s in
                           ("v69_sniper", "v69_sniper_shielded", "v69_shadow_sniper", "v68_sniper_shielded", "v61_turbo"))
        w(f"| {name} ({seg['n']}) | {cells} |")
    w("\nالقراءة: الظل ‏shadow يكسب ‏OOS23 ‏($34.16، الأفضل) ويحمي ‏OOS24 (أخير ‏$99.37 وDD ‏6.0% الأقل) وBTC22B جيباً ($6.95) — هدفه المعلن يتحقق في العرضي. لكنه يخسر ‏NOV26 وBTC22A (صفقات ظلية كانت رابحة هناك)، وراتبه الكلي ‏$1,421.95 < ‏v69_sniper ‏$1,719.59. ‏v69 عموماً أضعف من v68 في ‏NOV26/BTC22A (‏ZERO عند 0.75x وPOST_STOP_WEAK عند 1.0x يقتطعان رابحين) وأقوى راتباً إجمالاً بفضل ‏COIL_SNIPER + ‏B النظيفة.\n")

    w("\n---\n## 4. مصفوفة المقارنة الشاملة (جيب/أخير/ثروة $ · DD%)\n")
    for plan in ("salary", "weekly40", "weekly25", "ramp"):
        w(f"\n### {PL[plan]}\n\n| النظام | $100 | $300 | $500 |\n|---|---|---|---|")
        for s in ALL:
            cells = []
            for cap in ("100", "300", "500"):
                r = o["systems"][s][plan][cap]
                cells.append(f"{r['pocket']} / {r['final_active']} / {r['wealth']} · {r['maxdd_pct']}%")
            w(f"| {s} | " + " | ".join(cells) + " |")
    w("\n⚠️ أرقام الخزنات المركبة أُسّية بلا سقف سيولة (تحذير v65–v68 الثابت)؛ القراري: الراتب + DD + الاستمرارية الشهرية.\n")

    win = "v69_sniper_turbo"
    w(f"\n---\n## 5. الفائز الرقمي: {win} — شهراً بشهر وأسبوعاً بأسبوع\n")
    w("الفائز بالأرقام الخام (راتب $1,934.82 وخزنة40): ‏v69_sniper_turbo. **الافتراضي الحي ‏v69_sniper_shielded**: أقل ‏DD بين أدمغة v69 كاملة التنفيذ (راتب ‏16.8% / خزنة ‏16.6%) مع راتب ‏$1,398.89 وشهور ‏36/43 — أفضل توازن بقاء/استمرارية (الظل ‏shadow ‏DD أعلى 17.5% وسلسلته أطول رغم تفوقه العرضي، فيبقى وضعاً تجريبياً اختيارياً).\n")
    for plan in ("salary", "weekly40"):
        w(f"\n### {PL[plan]} — صافي PnL الشهري قبل السحب ($)\n\n| الشهر | $100 | $300 | $500 |\n|---|---:|---:|---:|")
        months = o["systems"][win][plan]["100"]["monthly_pnl"]
        for m in sorted(months):
            w(f"| {m} | {months[m]} | {o['systems'][win][plan]['300']['monthly_pnl'].get(m, 0)} | {o['systems'][win][plan]['500']['monthly_pnl'].get(m, 0)} |")
    wk = o["systems"][win]["weekly40"]["100"]["weeks"]
    for title, part in (("أول 24 أسبوعاً", wk[:24]), ("آخر 24 أسبوعاً", wk[-24:])):
        w(f"\n### {title} (خزنة40 {win} على $100)\n\n| الأسبوع | بداية $ | ربح $ | للجيب $ | نهاية $ |\n|---|---:|---:|---:|---:|")
        for r in part:
            w(f"| {r['week']} | {r['start']} | {r['pnl']:+.2f} | {r['swept']} | {r['end']} |")

    w("\n---\n## 6. المشغّل الحي v69 والحكم النهائي\n")
    w("`live_paper_runner_v69.py` (+ نسخة ‏`نسخة_فيوتشر_فول_اوبشن_v62/` وخدمة ‏trading-paper-v69): ‏`--brain` يدعم أدمغة ‏v69 الأربعة + ‏v68 الثلاثة + ‏v67 و`v61_turbo`، الافتراضي ‏`v69_sniper_shielded`، الفرامل المتدرجة والظل (0.0x) مطبقة داخل التدرج، و‏Weekly Vault Tracker + ‏`/vault` موروثة. باريتي ‏NOV26: ‏shielded كاش ‏$148.50 وshadow ‏$142.02 — كلاهما **26/26، ‏late=0**.\n")
    w("**الحكم:** القانون الرتيب أنظف هندسياً من استثناءات v68 الخلية‑بخلية، وCOIL_SNIPER اكتشاف حقيقي (‏PF 9.75) رفَع الراتب فوق v68، والفرامل المتدرجة أعطت أقل ‏DD لعقل هجومي (‏16.8%). لكن لا «ثورة»: ‏DD لم ينكسر جذرياً، والظل سيف ذو حدين (يحمي العرضي ويخصم الرابحين في الترند)، والشهور الرابحة ‏36/43 للجميع (لا 41/43). التوصية الملزمة: ورقي ‏v69_sniper_shielded، shadow كتجربة موازية اختيارية، ولا ضبط خلايا إضافي — ما تَبقّى يُحسم حياً فقط. الملفات: `lab_v69_sniper.py` · `lab_v69_report.py` · `results/v69_sniper.json` · `live_paper_runner_v69.py` · `results/forensic_blackbox_v69.json` · حفظ: وسم ‏`v68_golden_milestone` + ‏`archive_v68_golden/`.\n")
    (RES / "REPORT_AR_v69.md").write_text("\n".join(A), encoding="utf-8")
    print("rendered REPORT_AR_v69.md")


if __name__ == "__main__":
    main()
