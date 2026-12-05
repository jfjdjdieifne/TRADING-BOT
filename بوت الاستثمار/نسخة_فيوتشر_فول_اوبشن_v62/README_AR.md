# نسخة فيوتشر فول أوبشن v62 — البطل الرسمي المجمّد

**البطل:** `k1_bi_anchored_1x` (فيزياء هيكلية مُرساة STRUCT_COST=0.0010، رسم 0.04%) + عقل **v62 Cognitive Pro**:
C_DEFENSE ‏1.0x/1.0% (عدّاد خسارة≥1 أو صندوق <0.30%) · B_BASE ‏2.0x/2.2% · A_STRONG ‏3.0x/2.8% · A_PLUS ‏3.5x/3.2%.
النتيجة المرجعية: ‎+934.36$/43 شهراً عند 1x (PF 2.557، MaxDD ‏7.0%) — التفاصيل في `REPORT_AR_v62.md`.

## تشغيل البيبر تريدينغ (أمر واحد)

```bash
cd "بوت الاستثمار"
# إثبات تاريخي (نوفمبر 2026، تطابق 26/26 مع كتاب البطل):
../.venv/bin/python live_paper_runner_v62.py --feed local_replay --start 2026-11-01 --end 2026-11-21 --capital 100 --once
# بيبر حي من Binance Futures (بيانات عامة، بلا مفاتيح API، صفر مخاطرة):
../.venv/bin/python live_paper_runner_v62.py --feed binance_live --capital 100
# اختبار قتل الصفقة العارية (فشل ستوب ×3 ← إغلاق سوق فوري):
../.venv/bin/python live_paper_runner_v62.py --selftest
```

## المراقبة
- `results/paper_trading_state.json` — الكاش، المركز المفتوح، الصناديق المعلّقة (Step-4)، عدّاد الخسارة الحقيقية.
- `results/paper_trades_log.csv` — سجل الصفقات بأسعار USDT حقيقية (الشورت مترجم ومقوّم على tickSize).
- الداشبورد العربي يُطبع كل دورة في الطرفية.

## الدرع الخماسي
1. هامش ISOLATED + رافعة (1x–3.5x) تُضبط قبل الدخول.
2. ‏STOP_MARKET على المنصة (closePosition, MARK_PRICE) فور الدخول، يُحدّث عند BREAKEVEN ‏(+1.0R) وSWING_TRAIL ‏(+2.5R).
3. قتل الصفقة العارية خلال 3 ثوانٍ/3 محاولات ← إغلاق سوق فوري.
4. سقف ما قبل الصفقة: خسارة الستوب الهيكلي ≤ سقف الفئة (1.0–3.2%) والتصفية بعيدة أضعافاً عن الستوب (خطر تصفية 0%).
5. حالة JSON دائمة + سجل CSV + داشبورد عربي.

## الحد الأدنى لرأس المال
BTCUSDT أصغر عقد 0.001 BTC (‏≈$65–85) · ETHUSDT ‏0.01 ETH (‏≈$25–30) · الباقي $5.
**$30 هو الحد الأدنى العملي** (صفر صفقات مرفوضة على كتاب 43 شهراً)؛ $100 هو الأساس الرسمي.

## تحذير
الوضع الافتراضي PAPER دائماً. LIVE_BINANCE مقفل ويتطلب `PAPER_LIVE_CONFIRM=I_UNDERSTAND_REAL_MONEY` + مفاتيح API بمتغيرات بيئة — لا تُفعّله قبل أسابيع من البيبر الناجح. أرقام التراكم الأُسّية في التقرير ليست وعوداً؛ خطط الراتب/50/50 هي الأرقام القابلة للعيش.

## v63 — مركز قيادة التيليجرام (مضاف فوق هذه النسخة)
- `live_paper_runner_v63.py`: داشبورد مثبّت صامت، رادار Step 3→4، صندوق أسود (`/ai_export`)، عقل افتراضي `--brain v61_turbo` (أو `v62_pro`).
- تشغيل: `../.venv/bin/python live_paper_runner_v63.py --demo-telegram` (ديمو محلي) أو `--feed binance_live` على السيرفر.
- سحابياً: `bash setup_aws_paper_service.sh` بعد ضبط `TELEGRAM_BOT_TOKEN`/`TELEGRAM_CHAT_ID` — خدمة systemd ‏24/7. التفاصيل في `REPORT_AR_v63.md` داخل `results/` وفي هذه الحزمة.
