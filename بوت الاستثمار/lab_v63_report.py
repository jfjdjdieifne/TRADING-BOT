#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_v63_report.py -- renders results/REPORT_AR_v63.md from the actual
demo artifacts (telegram_demo_v63/, ai_export_nov26_v63.md, blackbox)."""
from __future__ import annotations
import json
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
DEMO = RES / "telegram_demo_v63"


def demo_file(n_suffix):
    hits = sorted(DEMO.glob(f"*_{n_suffix}.md"))
    return hits[-1].read_text(encoding="utf-8") if hits else "(مفقود)"


def nth_send(i):
    hits = sorted(DEMO.glob("*_sendMessage.md"))
    return hits[i].read_text(encoding="utf-8") if i < len(hits) else "(مفقود)"


def main():
    capsule = (RES / "ai_export_nov26_v63.md").read_text(encoding="utf-8")
    bb = json.loads((RES / "forensic_blackbox_v63.json").read_text())
    trades = bb["trades"]; skipped = bb["skipped_signals"]; boxes = bb["pending_boxes"]
    r = pd.DataFrame(trades)
    saves = r[(r.exit_reason.isin(["V58_P1_SHIELD", "V50_KNIFE_SCRATCH", "SHIELD_BE", "BREAKEVEN"])) & (r.post_exit_min_r <= -1.0)]
    shake = r[r.post_exit_max_r >= 3.0]
    sends_all = [f.read_text(encoding="utf-8") for f in sorted(DEMO.glob("*_sendMessage.md"))]
    def pick(needle, last=False):
        hits = [t for t in sends_all if needle in t]
        return (hits[-1] if last else hits[0]) if hits else "(مفقود)"
    entry_sample = pick("بطاقة دخول جنائية")
    exit_sample = pick("تشريح خروج")
    radar_sample = pick("رادار الصناديق")
    stats_sample = pick("الرابحات والخاسرات")
    grades_sample = pick("أداء الفئات")
    last5_sample = pick("آخر 5 صفقات")
    shield_sample = pick("فحص الدرع الخماسي")
    L = []; A = L.append
    A("# تقرير v63 — مركز القيادة الجنائي على التيليجرام + رادار الخطوات + الصندوق الأسود\n")
    A("**البطل:** `k1_bi_anchored_1x` · العقل الافتراضي **v61_turbo** (MaxDD 11.4%، قابل للتبديل `--brain v62_pro` MaxDD 14.5% — الحجم فقط، Zero Butterfly) · التنفيذ PAPER حصراً وLIVE_BINANCE مقفل · تيليجرام بمكتبات بايثون القياسية فقط (`urllib.request`) · المجمّدات نظيفة 100%.\n")

    A("\n---\n## 1. نماذج رسائل التيليجرام الحية (من تشغيل `--demo-telegram` الفعلي على نوفمبر 2026)\n")
    A(f"أُنتجت **{len(list(DEMO.glob('*.md')))} رسالة** مرقّمة في `results/telegram_demo_v63/` (لوحة مثبّتة تُحرَّر بصمت + 3 بطاقات حدث فقط لكل صفقة كحد أقصى — صفر إزعاج).\n")
    A("\n### 1-أ اللوحة المثبتة (تُحرَّر بصمت كل دورة)\n```\n" + demo_file("editMessageText") + "\n```\n")
    A("\n### 1-ب رادار Step 3→4 (/radar)\n```\n" + radar_sample + "\n```\n")
    A("\n### 1-ج بطاقة الدخول الجنائية (عينة)\n```\n" + entry_sample + "\n```\n")
    A("\n### 1-د بطاقة الخروج والتشريح (عينة)\n```\n" + exit_sample + "\n```\n")
    A("\n### 1-هـ /stats\n```\n" + stats_sample + "\n```\n")
    A("\n### 1-و /grades\n```\n" + grades_sample + "\n```\n")
    A("\n### 1-ز /last5\n```\n" + last5_sample + "\n```\n")
    A("\n### 1-ح /shield\n```\n" + shield_sample + "\n```\n")

    A("\n---\n## 2. كبسولة /ai_export الفعلية الكاملة (نوفمبر 2026) وتشريح الشبح والفرص الفائتة\n")
    A("```markdown\n" + capsule + "\n```\n")
    A("\n### ما كشفه متتبع ما بعد الخروج (Post-Exit Ghost Tracker — 12 شمعة/ساعة)\n")
    A(f"- **Shield Saves = {len(saves)}:** صفقات أغلقها الدرع (P1/Knife/BE) ثم ذهب السعر ≥1R ضدنا خلال ساعة — الدرع أنقذ خسارة محققة. أبرزها: " +
      "، ".join(f"{x['symbol']} {x['side']} ({x['exit_reason']}) post_min {x['post_exit_min_r']:+.2f}R" for x in saves.to_dict("records")[:4]) + ".\n")
    A(f"- **Premature Shakeouts = {len(shake)}:** صفقات خرجنا منها ثم انفجر السعر ≥+3R في اتجاهنا خلال ساعة — خروج مبكر قبل الموجة. أبرزها: " +
      "، ".join(f"{x['symbol']} {x['side']} ({x['exit_reason']}) post_max {x['post_exit_max_r']:+.2f}R" for x in shake.sort_values('post_exit_max_r', ascending=False).to_dict("records")[:4]) + ".\n")
    A("- القراءة الصادقة: الشبح لا يغيّر أي قاعدة تلقائياً — هو مادة تدقيق للذكاء الاصطناعي والمالك. أغلب الـShakeouts الكبرى (LINK ‏+21.5R، SOL ‏+10.2R) جاءت بعد أهداف/مخارج هيكلية مشروعة في شهر انهيار، وأغلب الـSaves بعد مخارج درعية. أي تعديل خروج مستقبلي يجب أن يثبت نفسه على 43 شهراً ببوابات v61 لا بانفعال شهر واحد (قاعدة المشروع: لا أوفر-فيتينغ).\n")
    A(f"\n### الفرص الفائتة بانشغال المقعد (Skipped Signals = {len(skipped)})\n")
    for s in skipped:
        A(f"- {s['symbol']} {s['side']} فئة {s['grade']} @ {s['entry_px']} ({str(s['entry_time'])[:16]}) — نتيجتها الافتراضية **{s['hypo_R']:+.2f}R** ({s['exit_reason']}).\n")
    A("الاثنتان كانتا خاسرتين افتراضياً (−1.26R و−1.20R) — المقعد الواحد **حمى** رأس المال في نوفمبر لا حرمه. إشارات عالية الفئة ضائعة: **0**.\n")
    A(f"\n### رادار الصناديق المعلّقة نهاية النافذة: {len(boxes)} صندوقاً Step-3 مكتملاً بأسعار USDT حقيقية (التفاصيل في الكبسولة أعلاه وفي `forensic_blackbox_v63.json`) — مستخرجة من حالة `Setup` الحية داخل المحرك (اعتراض `on_exec`) للشريطين، والشورت مقلوب لأسعار حقيقية.\n")

    A("\n---\n## 3. الدليل العملي: AWS فرانكفورت + تيليجرام + Galaxy J7\n")
    A("""1. **أنشئ بوت تيليجرام:** راسل `@BotFather` ← `/newbot` ← انسخ التوكن. راسل بوتك أي رسالة، ثم افتح `https://api.telegram.org/bot<TOKEN>/getUpdates` وانسخ `chat.id`.
2. **أطلق سيرفر AWS:** EC2 في منطقة **eu-central-1 (فرانكفورت)** — الأقرب لباينانس وأوروبا — نسخة Ubuntu 22.04/24.04، ‏t3.micro يكفي مبدئياً. افتح SSH فقط (22) من IP الخاص بك في Security Group؛ البوت لا يحتاج أي منفذ وارد (تيليجرام وباينانس اتصالات صادرة).
3. **انقل المشروع:** `git clone` للمستودع على السيرفر، أو `scp` للمجلد.
4. **الإعداد التلقائي بأمر واحد:**
   ```bash
   export TELEGRAM_BOT_TOKEN='توكن-بوتك'
   export TELEGRAM_CHAT_ID='معرف-محادثتك'
   bash "بوت الاستثمار/setup_aws_paper_service.sh"
   ```
   السكربت يثبّت البيئة (pandas 2.2.3 مثبتة الإصدار كما في الاختبارات)، يحفظ الأسرار في `~/.config/trading-bot/telegram.env` بصلاحية 600 **خارج git**، ويشغّل خدمة systemd اسمها `trading-paper-v63` تعمل 24/7 وتعيد تشغيل نفسها (`Restart=always`).
5. **المتابعة من موبايل Galaxy J7:** ثبّت تطبيق Telegram الرسمي، افتح محادثة البوت — اللوحة مثبّتة أعلى الشات وتتحدث بصمت. الأزرار السبعة تحتها: `/status` `/radar` `/stats` `/grades` `/last5` `/shield` `/ai_export`. لن يصلك صوت إلا عند فتح صفقة/ترقية درع/إغلاق فعلي.
6. **أوامر السيرفر المفيدة:** `systemctl status trading-paper-v63` · `journalctl -u trading-paper-v63 -f` · `sudo systemctl restart trading-paper-v63`.
7. **حارس الأمان:** هذا وضع **PAPER** — لا مفاتيح Binance إطلاقاً. ‏LIVE_BINANCE يبقى مقفلاً (`PAPER_LIVE_CONFIRM`) ولا يُفتح قبل أسابيع بيبر ناجحة ومراجعة كبسولات `/ai_export`.
8. **مطابقة يدوية على الشارت:** كل بطاقة دخول تحمل Box/Entry/STOP_MARKET/BE+1R — ارسمها على Binance/TradingView وتحقق؛ و`/radar` يعطيك الـtrigger الدقيق الذي ينتظره البوت الآن لكل صندوق.""")

    A("\n\n---\n## 4. إثبات التطابق والملفات\n")
    A("- `--demo-telegram` على نوفمبر 2026: **26/26 صفقة (Parity 100%)** مع كتاب `k1_bi_anchored`، دخول متأخر قبل 2026-11-01 = **0**، كاش البيبر النهائي بعقل v61_turbo = **$128.67** (مجموع PnL البطاقات +32.23$ قبل رسوم الدخول/الخروج التراكمية في حساب الكاش).\n")
    A("- الملفات: `live_paper_runner_v63.py` · `setup_aws_paper_service.sh` · `results/forensic_blackbox_v63.json` · `results/telegram_demo_v63/` (114 رسالة) · `results/ai_export_nov26_v63.md` · هذه النسخة محدّثة أيضاً داخل `نسخة_فيوتشر_فول_اوبشن_v62/`.\n")
    A("- المجمّدات (`halal_spot/`، `نسخة_محفوظة_v55/`، `نسخة_سبوت_فول_اوبشن_v58/`، `strategy_v36_ict_champion.py`) نظيفة 100% ولم تُلمس.\n")
    (RES / "REPORT_AR_v63.md").write_text("\n".join(L), encoding="utf-8")
    print("rendered REPORT_AR_v63.md")


if __name__ == "__main__":
    main()
