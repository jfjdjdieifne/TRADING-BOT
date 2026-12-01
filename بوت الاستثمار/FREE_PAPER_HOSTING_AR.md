# تشغيل Paper Trading مجاناً 24/7 بدون بطاقة ولا رقم هاتف

الحقيقة أولاً: لا توجد سحابة مجانية حقيقية 24/7 بدون بطاقة ائتمان لتشغيل
عملية طويلة العمر (Long-running process) بشكل موثوق:

| الخيار | مجاني؟ | بطاقة؟ | 24/7 حقيقي؟ | الحكم |
|---|---|---|---|---|
| Oracle Cloud Always Free | نعم | **يطلب بطاقة** للتحقق | نعم | مرفوض بشرطك |
| Koyeb / Fly.io / Railway | تجريبي | **يطلب بطاقة** غالباً | جزئي | مرفوض بشرطك |
| Render Free | نعم | لا | **ينام بعد 15 دقيقة** خمول | لا يصلح وحده |
| PythonAnywhere Free | نعم | لا | لا (مهام دائمة = مدفوع، إنترنت مقيّد بقائمة بيضاء، 100 ثانية CPU/يوم) | لا يصلح |
| **هاتف أندرويد قديم (Termux)** | **نعم 100%** | **لا** | **نعم** | **الموصى به** |
| **كمبيوترك في البيت** | **نعم** | **لا** | **نعم ما دام يعمل** | **البديل الأقوى** |

المشغّل `live_paper_runner_v70.py` لا يحتاج أي مفاتيح Binance إطلاقاً
(بيانات سعرية عامة + تنفيذ ورقي محاكى)، لذلك لا يوجد أي خطر على أموال
حقيقية في كل الخيارات التالية.

---

## الخيار 1 (الموصى به): هاتف أندرويد قديم + Termux

هاتف قديم موصول بالشاحن = سيرفر مجاني صامت يستهلك ~5 واط.

### الخطوات
1. ثبّت **Termux** من متجر **F-Droid** (نسخة متجر Play قديمة ومكسورة)،
   وثبّت معه إضافة **Termux:Boot** من F-Droid أيضاً (للإقلاع التلقائي).
2. افتح Termux ونفّذ:
```bash
pkg update -y && pkg install -y python python-pandas python-numpy git
termux-wake-lock
```
3. اجلب المشروع (إذا كان الريبو خاصاً: نزّل ZIP من GitHub بالمتصفح وفكّه،
   أو `git clone` مع تسجيل دخولك):
```bash
git clone https://github.com/jfjdjdieifne/TRADING-BOT.git
cd TRADING-BOT
```
4. أعد تشغيل install للمكتبات الناقصة إن لزم:
```bash
pip install requests
```
5. شغّل (انظر قسم تلغرام بالأسفل لضبط المتغيرات أولاً):
```bash
cd "بوت الاستثمار"
export TELEGRAM_BOT_TOKEN="توكن_بوتك"
export TELEGRAM_CHAT_ID="رقم_محادثتك"
nohup python live_paper_runner_v70.py --feed binance_live --capital 100 > paper.log 2>&1 &
```
الدماغ الافتراضي تلقائياً هو `v70_trap_skipper_turbo` — لا حاجة لأي وسيط.

### ليبقى حياً فعلاً
- أبقِ الهاتف موصولاً بالشاحن، وعطّل «تحسين البطارية» عن Termux من إعدادات
  أندرويد (Settings → Apps → Termux → Battery → Unrestricted).
- `termux-wake-lock` يمنع نوم المعالج.
- للإقلاع بعد إعادة التشغيل: ضع سكربت التشغيل في `~/.termux/boot/`:
```bash
mkdir -p ~/.termux/boot
cat > ~/.termux/boot/run_bot.sh <<'EOF'
#!/data/data/com.termux/files/usr/bin/sh
termux-wake-lock
cd "$HOME/TRADING-BOT/بوت الاستثمار"
export TELEGRAM_BOT_TOKEN="توكن_بوتك"
export TELEGRAM_CHAT_ID="رقم_محادثتك"
while true; do
  python live_paper_runner_v70.py --feed binance_live --capital 100 >> paper.log 2>&1
  sleep 10
done
EOF
chmod +x ~/.termux/boot/run_bot.sh
```
حلقة `while true` تعني: أي انهيار = إعادة تشغيل تلقائية بعد 10 ثوانٍ.
- تنبيه سلامة: هاتف موصول 24/7 — أزل الغطاء الخلفي إن أمكن، لا تضعه على
  قماش، وراقب انتفاخ البطارية أول أسبوع.

---

## الخيار 2: كمبيوترك (Windows أو Linux)

نفس الأوامر تقريباً. على Linux خدمة systemd تعيد التشغيل تلقائياً:

```ini
# /etc/systemd/system/trading-paper-v70.service
[Unit]
Description=Paper trading v70 trap_skipper_turbo
After=network-online.target

[Service]
WorkingDirectory=/home/YOU/TRADING-BOT/بوت الاستثمار
Environment=TELEGRAM_BOT_TOKEN=توكن_بوتك
Environment=TELEGRAM_CHAT_ID=رقم_محادثتك
ExecStart=/home/YOU/TRADING-BOT/.venv/bin/python live_paper_runner_v70.py --feed binance_live --capital 100
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```
```bash
sudo systemctl enable --now trading-paper-v70
journalctl -u trading-paper-v70 -f
```
على Windows: ملف `.bat` بحلقة `goto loop` حول أمر التشغيل نفسه، واختصار
له في مجلد Startup (`shell:startup`)، مع ضبط الطاقة على «عدم النوم أبداً».

سلبية وحيدة: صوت/حرارة الجهاز وفاتورة كهرباء بسيطة، وإذا انقطعت الكهرباء
توقف البوت حتى تعود (الهاتف ببطاريته يتجاوز انقطاعات قصيرة).

---

## ربط تلغرام (مشترك لكل الخيارات)

1. افتح تلغرام وتحدث مع **@BotFather** → `/newbot` → اختر اسماً وينتهي
   بـ `bot` → انسخ التوكن (شكله `123456:ABC-...`).
2. تحدث مع بوتك الجديد وأرسل أي رسالة (مثل `hi`).
3. لمعرفة Chat ID: تحدث مع **@userinfobot** وسيرسل رقمك، أو افتح:
   `https://api.telegram.org/bot<TOKEN>/getUpdates` وخذ `chat.id`.
4. ضعهما في `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` كما في الأمثلة
   أعلاه — المشغّل يقرأهما من البيئة فقط، وبدونهما يعمل Console فقط.
5. ستتلقى لوحة ملخّص مثبّتة تُحدّث بصمت (pinned dashboard) وتنبيهات
   الدخول/الخروج فور حدوثها، ويمكنك إرسال أوامر الحالة من نفس المحادثة.

قواعد أمان: التوكن = كلمة سر البوت. لا تنشره في Git ولا تشاركه؛ إذا
تسرّب، أعد إصداره من BotFather بـ `/revoke`. وكرر: **لا تضع أي مفتاح
Binance API** — الورقي لا يحتاجه أصلاً.

---

## واقعية الاختبار: ما الذي يشبه الحقيقي وما الذي لا يشبهه؟

يشبه الحقيقي: أسعار Binance الحية لحظة بلحظة، توقيت الإشارات نفسه،
إدارة الصفقة (BE عند ‎+1R، تتبّع عند ‎+2.5R)، الرسوم المحسوبة، وحالة
السوق التي ستواجهها فعلاً.
لا يشبهه تماماً: الانزلاق السعري الحقيقي لحظة التنفيذ وعمق دفتر الأوامر
عند أحجام كبيرة — عند رأس مال ‎$100‎ الورقي قريب جداً من الحقيقي،
والفروقات تظهر مع الأحجام الكبيرة فقط.

خطة اختبار مقترحة: أسبوعان على الأقل دون أي تدخّل يدوي، ثم قارن سجلّ
الصفقات الورقية بتوقعات المختبر (WR حول ‎52.8%‎ للصفقات المنفذة).

## الخلاصة بجملة واحدة
هاتف قديم + Termux + BotFather = سيرفر Paper Trading حيّ 24/7 بكلفة
صفر، بدون بطاقة ولا رقم هاتف ولا مفاتيح منصة — شغّل وانسه.
