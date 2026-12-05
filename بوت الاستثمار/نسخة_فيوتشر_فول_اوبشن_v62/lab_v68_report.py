#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v68_report.py -- renders results/REPORT_AR_v68.md."""
from __future__ import annotations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
LBL = {"v68_sniper": "v68_sniper", "v68_sniper_turbo": "v68_sniper_turbo",
       "v68_sniper_shielded": "v68_sniper_shielded", "v67_shredder": "v67_shredder",
       "v67_beast": "v67_beast", "v61_turbo": "v61_turbo", "fixed2": "Fixed 2x", "fixed3": "Fixed 3x"}
PL = {"salary": "راتب شهري 100%", "weekly40": "خزنة أسبوعية 40/60",
      "weekly25": "خزنة أسبوعية 25/75", "ramp": "تدبيل ×3 ثم 50%"}
ALL = list(LBL)


def main():
    o = json.loads((RES / "v68_sniper.json").read_text())
    A = []; w = A.append
    w("# تقرير v68 — القناص الجنائي (v68_structural_sniper)\n")
    w("القوانين: محرك البطل ‏k1_bi_anchored حرفياً، ‏Zero Butterfly (تحجيم فقط)، تصنيف هيكلي لحظة الدخول (‏risk_pct + score) دون أي اسم عملة/تاريخ، ‏MIN_NOTIONAL مفعّل، والمجمّدات الأربعة نظيفة. كتاب 43 شهراً (1,623 صفقة) + فجوات مبنية من نقاط حفظ المحرك.\n")

    w("\n---\n## 1. الجدول المتقاطع الكامل (risk × score × streak) — 1x\n")
    w("| الصندوق | score | streak=0 (n·WR%·PF·صافي$·R≥5) | streak=1 | streak≥2 |\n|---|---|---|---|---|")
    ct = o["crosstab"]
    for wide in ("wide", "narrow"):
        for sc in ("0", "1", "2", "3", ">=4"):
            cells = []
            for st in ("0", "1", ">=2"):
                s = ct[f"{wide}|score{sc}|streak{st}"]
                cells.append(f"{s.get('n', 0)}·{s.get('wr', '—')}·{s.get('pf', '—')}·{s.get('net_1x', '—')}·{s.get('R5', '—')}" if s.get("n") else "0·—·—·—·—")
            w(f"| {'≥0.30%' if wide == 'wide' else '<0.30%'} | {sc} | " + " | ".join(cells) + " |")
    w("\n**قرارات الجدول المعلنة:** (أ) ‏wide/score2: ‏PF ‏3.26 نظيفاً لكن **1.74 عند ‏streak=1 و0.37 عند ‏streak≥2** → في ‏v68_sniper تُخفَّض هذه الخلية إلى ‏1.5x (سقف 1.8%) بدل 2.5x. (ب) ‏wide/score3 يتقوى بعد الستوب (‏streak1 ‏PF 2.87، ‏streak≥2 ‏PF 13.55) وwide/score≥4 ‏PF ‏4.19/5.71 — يُحرَّران كاملاً مهما كان streak. (ت) تحذير موثق: ‏wide/score1/streak1 خلية خاسرة (‏PF 0.54، ‏n=43) ومع ذلك تبقى داخل ‏B بالمواصفة — نقطة مراقبة ورقية أولى. (ث) ‏narrow/score3/streak≥2 ‏PF شاذ إحصائياً (n=5) ويبقى ‏NOISE لأن ‏risk<0.30 — انضباط القاعدة فوق إغراء الخلية الصغيرة.\n")

    w("\n---\n## 2. الأنظمة على 43 شهراً ($100) والفجوات\n")
    w("الأدمغة: ‏NOISE ‏1.0x/1.0% (‏score=0 أو ‏risk<0.30 مهما كان streak) · ‏sniper: ‏B ‏2.5x/2.4% (و1.5x للخلية أعلاه)، ‏A ‏4.0x/3.2%، ‏A+ ‏4.5x/3.5% · ‏turbo: ‏B ‏2.8x/2.6%، ‏A ‏4.5x/3.4%، ‏A+ ‏5.0x/3.5% · ‏shielded = turbo + فرامل قمة ‏5%/−35%. التصفية 0.0% بنيوياً (هامش معزول، خسارة قصوى ≤3.5% بستوب هيكلي، والتصفية أبعد عشرات الأضعاف).\n")
    w("| النظام | راتب جيب $ (DD%) | خزنة40 جيب/أخير/ثروة $ (DD%) |\n|---|---|---|")
    for s in ALL:
        sa = o["systems"][s]["salary"]["100"]; wk = o["systems"][s]["weekly40"]["100"]
        w(f"| {LBL[s]} | {sa['pocket']} ({sa['maxdd_pct']}%) | {wk['pocket']} / {wk['final_active']} / {wk['wealth']} ({wk['maxdd_pct']}%) |")
    w("\n**الفجوات (راتب $100: جيب/أخير/DD%):**\n")
    w("| المقطع | n | sniper | sniper_turbo | shielded | shredder | beast | turbo | fixed2 | fixed3 |\n|---|---:|---|---|---|---|---|---|---|---|")
    for name, seg in o["segments"].items():
        cells = " | ".join(f"{seg[s]['pocket']}/{seg[s]['final']}/{seg[s]['maxdd_pct']}" for s in ALL)
        w(f"| {name} | {seg['n']} | {cells} |")
    w("\nقراءة صادقة: براتب $100 القناص ‏$1,622.82 والتربو-قناص ‏$1,803.54 — الأفضل بين كل الأنظمة الذكية لكنه **لا يتفوق على ‏Fixed3x الأعمى ‏($1,796.38 عند التربو-قناص تعادل تقريباً)** وDD الراتب بقي ‏21.6–24.5% ولم ينكسر كما أملت الفرضية (حبس الضوضاء لم يخفض DD لأن التراجعات تصنعها سلاسل ‏B/A المرفوعة نفسها). الفرامل تخفض ‏DD إلى ‏17.2–18.5% وتبقى فوق ‏turbo ‏(13.2%). في الفجوات: نوفمبر26 وBTC-ربيع22 تفوق واضح، ‏OOS23 تعادل مع beast، ونيسان24/شتاء22 خسارة شعرة كالعادة. أرقام الخزنة الأسبوعية المركبة (مئات الآلاف) **خيال تراكمي بلا سقف سيولة** — القرارية هي خطة الراتب وDD.\n")

    w("\n---\n## 3. مصفوفة المقارنة الشاملة (جيب/أخير/ثروة $ · DD%)\n")
    for plan in ("salary", "weekly40", "weekly25", "ramp"):
        w(f"\n### {PL[plan]}\n\n| النظام | $100 | $300 | $500 |\n|---|---|---|---|")
        for s in ALL:
            cells = []
            for cap in ("100", "300", "500"):
                r = o["systems"][s][plan][cap]
                cells.append(f"{r['pocket']} / {r['final_active']} / {r['wealth']} · {r['maxdd_pct']}%")
            w(f"| {LBL[s]} | " + " | ".join(cells) + " |")
    for s in ("v68_sniper", "v68_sniper_turbo", "v68_sniper_shielded"):
        r40 = o["systems"][s]["weekly40"]["100"]; r25 = o["systems"][s]["weekly25"]["100"]
        sa = o["systems"][s]["salary"]["100"]
        w(f"\n{LBL[s]} ($100): راتب متوسط شهر ‏PnL ‏{sa['avg_month_pnl']}$ · أسبوع ‏{sa['avg_week_pnl']}$ · أسوأ 4 خسائر ‏{sa['worst4']}$ ({sa['worst4_pct']}%) · مرفوضة ‏{sa['rejected']} | سحب خزنة40 أسبوعياً/سنة {r40['weekly_pocket_by_year']} | خزنة25 {r25['weekly_pocket_by_year']}")

    win = "v68_sniper_turbo"
    w(f"\n---\n## 4. الفائز بالأرقام الخام: {win} — شهراً بشهر وأسبوعاً بأسبوع\n")
    w("معيار الفوز: أعلى ثروة خزنة40 بين أدمغة v68 (مع التحذير التراكمي أعلاه؛ وبخطة الراتب القرارية هو أيضاً الأول ‏$1,803.54). الافتراضي الحي مع ذلك ‏v68_sniper_shielded لخفض DD.\n")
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

    w("\n---\n## 5. المشغّل الحي v68 والحكم\n")
    w("`live_paper_runner_v68.py` (+ نسخة في `نسخة_فيوتشر_فول_اوبشن_v62/` وخدمة ‏trading-paper-v68 في ‏setup_aws): ‏`--brain v68_sniper_shielded` (افتراضي) / `v68_sniper_turbo` / `v68_sniper` / أدمغة v67 و`v61_turbo` مرجعاً، مع ‏Weekly Vault Tracker وأمر ‏`/vault`. ديمو نوفمبر 2026: **باريتي ‏26/26**، ‏late=0، كاش ‏$170.46 وجيب ‏$20.41 (shielded).\n")
    w("**الحكم:** القناص يصحح ظلماً حقيقياً (نخبة ما بعد الستوب كانت محبوسة عند 1.0x رغم ‏PF 6.05 مجمّعة) ويرفع راتب $100 إلى ‏$1,804 مقابل ‏$866 للبطل المرجعي، لكنه لا يكسر ‏DD (‏24.5% راتب) ولا يتفوق جوهرياً على ‏Fixed3x إلا بذكاء الدفاع النسبي (NOISE محبوس بدل رفع الكل). التوصية: ورقي ‏shielded (‏DD ‏17–18%) ومراقبة خلية ‏wide/score1/streak1 أسبوعياً؛ أي تعديل إضافي على الخلايا الآن سيكون أوفر-فيتينغ داخل العينة. الملفات: `lab_v68_sniper.py` · `lab_v68_report.py` · `results/v68_sniper.json` · `live_paper_runner_v68.py` · `results/forensic_blackbox_v68.json`.\n")
    (RES / "REPORT_AR_v68.md").write_text("\n".join(A), encoding="utf-8")
    print("rendered REPORT_AR_v68.md")


if __name__ == "__main__":
    main()
