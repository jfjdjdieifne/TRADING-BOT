#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v70_report.py -- renders results/REPORT_AR_v70.md."""
from __future__ import annotations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
ALL = ["v70_sniper", "v70_sniper_turbo", "v70_smart_shielded", "v70_trap_skipper_turbo",
       "v70_trap_skipper_shielded", "v69_sniper", "v69_sniper_turbo", "v69_sniper_shielded",
       "v69_shadow_sniper", "v68_sniper", "v68_sniper_turbo", "v68_sniper_shielded",
       "v67_beast", "v61_turbo", "fixed2", "fixed3"]
PL = {"salary": "راتب شهري 100%", "weekly40": "خزنة أسبوعية 40/60",
      "weekly25": "خزنة أسبوعية 25/75", "ramp": "تدبيل ×3 ثم 50%"}


def main():
    o = json.loads((RES / "v70_sniper.json").read_text())
    A = []; w = A.append
    w("# تقرير v70 — أوميغا سنايبر (Causal State Expectancy Law & Trap-Skipper)\n")
    w("**حفظ v69:** الوسم ‏`v69_monotonic_milestone` على ‏`7bca675` (مدفوع) + ‏`بوت الاستثمار/archive_v69_monotonic/`. لم يُلمس أي ملف ‏v68/v69 ولا المحرك ‏k1_bi_anchored ولا المجمّدات الأربعة. ‏Zero Butterfly صارم: ‏streak يتحدث من ‏R الأصلي لكل صفقة حتى لو نُفذت ‏0.0x — فشل الفخ في الظل يرفع ‏streak ويُفعّل ‏COIL/SPRING بأموال حقيقية. (تنقيح عددي: المواصفة قالت «8 فئات» لكنها عدّدت 9 تسميات؛ المُطبق هو التسميات التسع كما هي.)\n")

    w("\n---\n## 1. فئات v70 على الكتاب (1x) — التحقق الجنائي\n")
    w("| الفئة | n | WR% | PF | صافي 1x $ | R≥5 | R≥10 |\n|---|---:|---:|---:|---:|---:|---:|")
    for c, s in o["classes"].items():
        w(f"| {c} | {s['n']} | {s['wr']} | {s['pf']} | {s['net_1x']} | {s['R5']} | {s['R10']} |")
    w("\nالتحقق: ‏**STOP_HUNT_TRAP خاسرة فعلاً** (‏n=154، ‏PF 0.544، ‏−$33.32) وZERO_TRAP ميتة (‏PF 1.039) — مجموع ‏SKIP_SET = ‏476 صفقة صافيها التاريخي عند الأحجام المرفوعة سالب. والمفجرتان حقيقيتان: ‏COIL_SNIPER ‏PF **9.747** وSPRING_SNIPER ‏PF **12.081** (‏WR 71.0%). لكن انتبه: عند أحجام v70 الفعلية لم تكن الفخاخ نزيفاً ضخماً (‏grade_pnl للفخاخ في ‏v70_sniper_turbo: ‏−$12.84 فقط لأنها أصلاً عند 1.0x) — قيمة التخطي تظهر في ‏WR المنفذ لا في الدولارات المباشرة.\n")

    w("\n---\n## 2. المقاييس الإلزامية ($100، راتب)\n")
    w("| النظام | منفذة | ظل | مرفوضة | Executed WR% | شهور رابحة | Max Lose | أسوأ4 $ (%) | DD راتب% | DD خزنة40% | راتب جيب $ | خزنة40 ثروة $ |\n|---|---:|---:|---:|---:|---|---:|---|---:|---:|---:|---:|")
    for s in ALL:
        sa = o["systems"][s]["salary"]["100"]; wk = o["systems"][s]["weekly40"]["100"]
        w(f"| {s} | {sa['executed']} | {sa['shadow']} | {sa['rejected']} | {sa['executed_wr']} | {sa['profitable_months']} ({sa['profitable_months_pct']}%) | {sa['max_lose_streak']} | {sa['worst4']} ({sa['worst4_pct']}%) | {sa['maxdd_pct']} | {wk['maxdd_pct']} | {sa['pocket']} | {wk['wealth']} |")

    w("\n---\n## 3. المواجهة الرباعية: v68 ↔ v69 ↔ v70_smart_shielded ↔ v70_trap_skipper_shielded\n")
    quad = ("v68_sniper_turbo", "v69_sniper_turbo", "v70_smart_shielded", "v70_trap_skipper_shielded")
    w("| | v68_turbo | v69_turbo | v70_smart_shielded | v70_skipper_shielded |\n|---|---|---|---|---|")
    def cell(s, k):
        return o["systems"][s]["salary"]["100"][k]
    w(f"| راتب جيب $ | {cell(quad[0],'pocket')} | {cell(quad[1],'pocket')} | {cell(quad[2],'pocket')} | {cell(quad[3],'pocket')} |")
    w(f"| DD راتب % | {cell(quad[0],'maxdd_pct')} | {cell(quad[1],'maxdd_pct')} | {cell(quad[2],'maxdd_pct')} | {cell(quad[3],'maxdd_pct')} |")
    w(f"| Executed WR% | {cell(quad[0],'executed_wr')} | {cell(quad[1],'executed_wr')} | {cell(quad[2],'executed_wr')} | {cell(quad[3],'executed_wr')} |")
    w(f"| شهور رابحة | {cell(quad[0],'profitable_months')} | {cell(quad[1],'profitable_months')} | {cell(quad[2],'profitable_months')} | {cell(quad[3],'profitable_months')} |")
    w(f"| Max Lose Streak | {cell(quad[0],'max_lose_streak')} | {cell(quad[1],'max_lose_streak')} | {cell(quad[2],'max_lose_streak')} | {cell(quad[3],'max_lose_streak')} |")
    w("\n**الفجوات الخمس (راتب: جيب/أخير/DD% · منفذة/ظل):**\n")
    w("| المقطع | v68_turbo | v69_turbo | v70_smart | v70_skipper_shielded |\n|---|---|---|---|---|")
    for name, seg in o["segments"].items():
        cells = " | ".join(f"{seg[s]['pocket']}/{seg[s]['final']}/{seg[s]['maxdd_pct']} · {seg[s]['executed']}/{seg[s]['shadow']}" for s in quad)
        w(f"| {name} ({seg['n']}) | {cells} |")
    w("\nالقراءة الصادقة: التخطي يرفع ‏Executed WR إلى ‏52.7–52.8% (من 49.5%) كما وعدت الفرضية، ويكسب ‏OOS24 راتباً صغيراً ($1.19 للتربو) وBTC22B، لكنه **لا يرفع راتب الكتاب ولا يخفض DD ولا الشهور الرابحة (35/43 < 36/43)** — لأن الفخاخ عند 1.0x لم تكن تنزف كثيراً أصلاً، ولأن بعض «الفخاخ» كانت كاسرات سلسلة/رابحات جزئياً في الترند (NOV26 ينخفض ‏58→45). والدرع الانتقائي (smart) أضعف من فرامل v69 المتدرجة (‏DD 20.3% مقابل 16.8%): إبقاء النخبة قوية أثناء التراجع يعني بقاء التقلب. الخلاصة الرقمية: أفضل راتب ‏v70_sniper_turbo ‏$2,014.22، وأفضل توازن v70 هو ‏smart_shielded (‏DD 20.3%)، لكن **v69_sniper_shielded (‏DD 16.8%، راتب $1,398.89) يبقى أقل DD في العائلة كلها**.\n")

    w("\n---\n## 4. مصفوفة المقارنة الشاملة (جيب/أخير/ثروة $ · DD%)\n")
    for plan in ("salary", "weekly40", "weekly25", "ramp"):
        w(f"\n### {PL[plan]}\n\n| النظام | $100 | $300 | $500 |\n|---|---|---|---|")
        for s in ALL:
            cells = []
            for cap in ("100", "300", "500"):
                r = o["systems"][s][plan][cap]
                cells.append(f"{r['pocket']} / {r['final_active']} / {r['wealth']} · {r['maxdd_pct']}%")
            w(f"| {s} | " + " | ".join(cells) + " |")
    w("\n⚠️ أرقام الخزنات أُسّية بلا سقف سيولة؛ القراري: الراتب + DD + الاستمرارية + WR المنفذ.\n")

    win = "v70_sniper_turbo"
    w(f"\n---\n## 5. أفضل نظام رقمياً: {win} — شهراً بشهر وأسبوعاً بأسبوع\n")
    w("الأفضل راتباً. الافتراضي الحي ‏v70_trap_skipper_shielded بطلب المواصفة (توازنه قريب: راتب $1,733.60، ‏WR منفذ 52.7%، ‏DD خزنة 19.6%)، مع توثيق أن ‏v70_smart_shielded بديل شبه مكافئ وv69_sniper_shielded ما زال بطل الـDD.\n")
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

    w("\n---\n## 6. المشغّل الحي v70 والحكم النهائي\n")
    w("`live_paper_runner_v70.py` (+ ‏`نسخة_فيوتشر_فول_اوبشن_v62/` وخدمة ‏trading-paper-v70): أدمغة ‏v70 الخمسة + ‏v69 وv68 وv67 و`v61_turbo`، الافتراضي ‏`v70_trap_skipper_shielded`، التخطي ‏0.0x والدرع الانتقائي داخل التدرج، ‏Weekly Vault + ‏`/vault`. باريتي ‏NOV26: ‏26/26، ‏late=0، كاش $140.11 (منها صفقات ظلية مسجلة بلا مخاطرة).\n")
    w("**الحكم:** قانون الحالات السببية أصدق وصفاً للكتاب (فخ ‏0.544 ومفجرتان ‏>9.7)، والتخطي يحقق وعد ‏WR المنفذ (52.8%)، لكن الترجمة الدولارية محدودة لأن الفخاخ كانت مقيدة أصلاً عند 1.0x. لا يوجد هنا كسر ‏DD: الأبطال الثلاثة حسب الهدف — راتب: ‏v70_sniper_turbo ‏($2,014) · ‏WR نظيف: ‏skippers · ‏DD أدنى: ‏v69_sniper_shielded ‏(16.8%). التوصية: الورقي بالافتراضي المطلوب ‏trap_skipper_shielded مع إبقاء ‏v69_sniper_shielded مرجع DD حياً، ووقف ضبط الخلايا — الفروقات المتبقية داخل ضجيج العينة. الملفات: `lab_v70_sniper.py` · `lab_v70_report.py` · `results/v70_sniper.json` · `live_paper_runner_v70.py` · `results/forensic_blackbox_v70.json`.\n")
    (RES / "REPORT_AR_v70.md").write_text("\n".join(A), encoding="utf-8")
    print("rendered REPORT_AR_v70.md")


if __name__ == "__main__":
    main()
