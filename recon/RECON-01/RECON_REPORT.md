# تقرير الاستطلاع للقراءة فقط — RECON-01

**المستودع:** `/home/user/TRADING-BOT`  
**الفرع الحالي:** `arena/18f75fe9-trading-bot`  
**HEAD المحلي:** `02cbea5f51cd04983f677878b10bdcef7d91816d` — `v62 Phase1.5 checkpoint: E1 k=0.20 IS n=721 final 529.54 Calmar(CAGR) 4.97 maxDD 26.18% R>=10 24`  
**التاريخ:** 2026-12-05 (UTC)  
**المنهجية:** قراءة فقط — صفر backtest، صفر تعديل على ملفات متعقّبة، صفر commit/push. كل المخرجات تحت `recon/RECON-01/` فقط.  
**النسخة البعيدة المرجعية:** tag `v60-final` → `2066078d042b39c7585b284ec5ce94ef7441e50d`، فرع `data-v60` → `a9ca10bf92ae6d28a3eadd3270777e153af1e417`، فرع `results-v60` → `a15790ba4c6885eb9254b38ac04f3fa424a8a0c6`.

**ملفات هذا الاستطلاع في `recon/RECON-01/`:**

| الملف | الوصف |
|---|---|
| `RECON_REPORT.md` | هذا التقرير (عربي، مرتب Tasks 1→6) |
| `candle_inventory.csv` + `candle_inventory_full.csv` | جرد كامل 1,121 ملف شموع (1,120 `.csv.gz` + `btc-1h.json`) مع SHA256 وعدد الصفوف والطوابع والفجوات |
| `champion_config.txt` | الإعداد المجمد الكامل لـ `x2_s3fast24` / `RB` / `v60-final` + الافتراضات الموروثة |
| `code_extracts.md` | مقتطفات حرفية مرقّمة الأسطر من `engine_v60.py` و`guard.py` و`strategy_v36_ict_champion.py` |
| `books_IS.csv` | نسخة SHA256 مطابقة لـ `phase24b/x2__IS__through_1bp__s2__f10.0.csv` (510 صفوف) |
| `books_B_open.csv` | نسخة SHA256 مطابقة لـ `phase24b/x2__B_open__through_1bp__s2__f10.0.csv` (708 صفوف) |
| `books_OOS_C.csv` | نسخة SHA256 مطابقة لـ `phase24b/x2__OOS_C__through_1bp__s2__f10.0.csv` (949 صفوف) |
| `books_OOS_A_companion.csv` | مرافق `x2__OOS_A__through_1bp__s2__f10.0.csv` (429 صفوف) |
| `books_B_open_touch_s0_companion.csv` | مرافق `x2__B_open__touch__s0__f10.0.csv` (756 صفوف) |
| `metrics_partial_B_open_IS_OOS_A_OOS_C_f10.csv` | مقاييس RB الأربعة |
| `metrics_partial_B_open_IS_f10.csv` | مقاييس B_open المتفائلة |
| `ticks_base8.json` | tick sizes للعملات الثماني |
| `config_v60.json` | تسجيل Phase-0 |
| `universe_v1.json` | تسجيل الكون |
| `trials.csv` | نسخة SHA256 مطابقة لـ `results/v60/trials.csv` (47 صفاً) |

---

## Task 1 — بنية المستودع والملفات الثقيلة

### 1.1 شجرة الجذر (عمق 3)

```
TRADING-BOT/
├── .github/workflows/
│   ├── fetch_v60_data.yml
│   └── run_v60_cell.yml
├── .gitignore
├── GITHUB_SYNC.md
├── LINK_v70_engine_view.png
├── README_OWNER.txt
├── UPDATE_NOTES_2026-09-29.txt
├── bench_stages.py
├── config_btc_recommendations.json
├── fetch_nov_dec_data.py
├── run_btc_causal_recommendations.py
├── run_btc_may_2026.bat / .py
├── zzz.txt (2.35 MB)
├── b1_hard_tests/ (HARD_RESULTS.md, HARD_TEST_PLAN.md, hard_expectations.json, run_hard.py)
├── b1_independent_check/ (INDEPENDENT_EXPECTATIONS.json, RESULTS.md, run_check.py)
├── deliverables/ (~90 ملفاً، منها 23_AUDITOR_PACKAGE_COMPLETE_MERGED.md = 2.84 MB)
├── field_runner/ (binance_kline_downloader.py, pipeline.py, runner_btc_may_2026.py, config/, runner_tests/)
├── halal_spot/ (انظر 1.3)
├── project/ (README_LAST_STATE.md, README_LOCAL.md, ...)
├── smc_v4_multisleeve_package/ (انظر 1.3)
├── بوت الاستثمار/ (انظر 1.2)
└── recon/RECON-01/ (مخرجات هذا الاستطلاع فقط)
```

ملاحظة: لا يوجد `./v60_lab` في الجذر. المختبر الصحيح هو `بوت الاستثمار/v60_lab/`.

### 1.2 شجرة `بوت الاستثمار/v60_lab` (Halal Spot V60–V62)

```
بوت الاستثمار/v60_lab/
├── analyze_24a.py
├── assemble_final.py
├── audit2.py
├── audit_fidelity.py
├── cells_batch.json
├── complete_universe.py
├── config_v60.json
├── data_audit.py
├── diagnose_sec3.py
├── driver_stage1.py
├── engine_v60.py (288 سطراً — الغلاف + monkey-patch + preset المجمد)
├── fetch_history.py (جالب Binance Vision → parquet)
├── fetch_stats.json
├── guard.py (22 سطراً — حارس B_sealed)
├── listing_first_candle.json
├── m_harvest.py
├── metrics_v60.py
├── oracle_ceiling.py
├── paper_trader.py
├── parity_check.py
├── reconcile_sec1.py
├── run_24b.py (مشغّل RB المجمد)
├── run_cell.py
├── run_dual_frequency.py
├── run_v61.py
├── run_v62.py
├── sec34_explosions.py
├── sec36_adverse.py
├── stress_books.py
├── universe_v1.json
└── tests/
    ├── test_causality.py
    └── test_causality_v2.py
```

### 1.3 شجرة `halal_spot` وكل مجلدات `results`

**`halal_spot/` (الحزمة المجمدة الأقدم):**
```
halal_spot/
├── HANDOFF_V19.md ... HANDOFF_V37.md, README.md, STRATEGY_CONTEXT_V18.md
├── _*.py / _batch*.sh / audit_v*.py / lab_v27..v39*.py / backtest.py
├── build_5m_from_1m.py, fetch_binance_5m.py
├── data/
│   ├── BTCUSD_5m/ (8 ملفات 2019..2026)
│   ├── XAUUSD_1m_histdata/ (82 ملفاً)
│   └── binance_5m/ (8 عملات × 47 ملفاً شهرياً)
├── engine/causal_primitives.py
├── reference/ (HalalSpotInstitutionalSniperV1.py, main_v18.py, qc_*.py, strategy_v12_port.py, test_v4_zero_lookahead.py)
├── results/ (963 ملفاً + v47_engine..v51_engine)
└── tests/ (test_main_v18_spec.py, test_zero_lookahead.py)
```

**`بوت الاستثمار/results/` (المستوى 1):**
```
REPORT_AR_v1.md ... REPORT_AR_v70.md (بما فيها v58..v70 للفيوتشر)
AUDIT_PACK_2WEEKS_AR.md, BOT_RESULTS_SUMMARY_AR.md, HIDDEN_TRAP_HUNT_AR.md, ...
paper_trades_log.csv (26 صفقة فيوتشر ورقية — انظر Task 4)
paper_trading_state.json
oos_2023_08_09/, oos_2024_04/, spot_unleashed/, telegram_demo_v63/
v48_engine/ ... v59_engine/ (+ v59_engine_raw)
v60/ (انظر أدناه)
v60_cells/, v60_engine/, v60_engine_raw/
v61/ (control__IS.csv فقط)، v61_cells/, v61_engine/, v61_engine_raw/
v62/ (e1_k0.20__IS__through_1bp__s2.csv فقط)
v64_resim/, v65_resim/, v66_resim/, v71_candle43/
trades_v37_B0_*.csv (5 نوافذ)
```

**`بوت الاستثمار/results/v60/` (Halal Spot V60):**
```
AUDIT2.md, DECISIONS.md, DUAL_FREQ_REPORT.md, FIDELITY_AUDIT.md,
FINAL_REPORT.md, OOS_D_REGISTRATION.md, ORACLE_CEILING.md,
PHASE_0.md, PHASE_1.md, PHASE_2_4A.md, PHASE_2_4E_REGISTRATION.md,
PHASE_2_INTERIM.md, README_PAPER.md, graveyard.md, التقرير_الكامل.md
audit/ (35 ملفاً: RB/E1 × Bopen/IS × 8 تدقيقات + summary.json)
causality_v2/ (full_dict_run.csv + 5 sabotage_*.json)
cells/ (44 ملفاً: C1A/E1/H1/H4/H8/MX/D1/DLY/SEALED + metrics_log.csv)
diag/ (14 ملفاً: bootstrap, loco, sec1/sec31..sec36, sensitivity)
dual/ (6 ملفات harvest/monthly)
oracle/ (monthly_*.csv, summary.csv, waves_*.csv, worst10.csv + h1_cache/ 16 ملفاً)
paper/ (replay_trades.csv 10 صفقات + weekly_report.csv 3 أسابيع)
parity/ (5 ملفات W1/W2/OLD7/MOD_Y1/MOD_Y2)
phase24b/ (5 كتب x2__*.csv + metrics_partial_*.csv + ticks_base8.json)
phase24a_*.csv/json (5 ملفات تشخيص العمق)
trials.csv (47 صفاً)
```

**`بوت الاستثمار/results/v61` و`v62`:** ملف واحد لكل منهما فقط (انظر Task 4).

**`smc_v4_multisleeve_package/results/`:** `charts/` (2 PNG) + 5 `summary_*.json` + 15 `trades_*.csv` + 4 PNG مقارنة.

### 1.4 الملفات >1MB (128 ملفاً، باستثناء `.git` و`recon/`)

العدد الإجمالي: **128 ملفاً**. الأكبر:

| الحجم | المسار |
|---|---|
| 36.64 MB | `halal_spot/results/equity_v18.csv` |
| ~25.1–26.2 MB × ~55 | `halal_spot/results/equity_v24..v31*.csv` (v24, v26–v30 بكل فروعها) |
| 8.94 MB | `study_replay_stop_v1.json` |
| 8.72 MB | `step_replay_stop_v1.json` |
| 2.84 MB | `deliverables/23_AUDITOR_PACKAGE_COMPLETE_MERGED.md` |
| 2.69 MB | `selection_records_v1.jsonl.gz` |
| 2.35 MB | `zzz.txt` |
| 1.60–2.00 MB × 24 | `BTCUSD_5m/*.csv.gz` (8 سنوات × 3 مجلدات: `بوت الاستثمار/data`، `halal_spot/data`، `smc_v4_multisleeve_package/data`) |
| >1 MB | `v60/cells/{E1_OOSC_k030, H1S2_OOSC, MX_OOSC_opt, E1_Bopen_k030, C1A_OOSC_t2.5_f0.5}.csv` وكتب فيوتشر `v64..v66_resim` |

القائمة الكاملة مرتبة بالحجم موجودة في سجل الفحص (الأمر: `find . -path ./.git -prune -o -path ./recon -prune -o -type f -size +1M -printf "%s %p\n" | sort -rn`).

### 1.5 التمييز بين المسارين المتوازيين V60+

| الوجه | Halal Spot V60 (`v60_lab/`) | Futures V59–V71 (الموازي) |
|---|---|---|
| المحرك | `بوت الاستثمار/strategy_v36_ict_champion.py` (5,802 سطراً) + غلاف `v60_lab/engine_v60.py` (288 سطراً) | `بوت الاستثمار/strategy_v59_futures_engine.py` (6,034 سطراً) |
| الاتجاه | **long-only**، spot، leverage 1.0، بدون short/interest | **long/short**، USDT-M futures، `FUT_LEVERAGE` 1/2/3، `FUTURES_COST=0.0004` |
| الرسوم | `FEE=0.001` (10 bps/جهة) + slippage | `FEE=0.0004` (4 bps/جهة) |
| التقارير | `results/v60/FINAL_REPORT.md` + `التقرير_الكامل.md` | `results/REPORT_AR_v59..v70.md` + `live_paper_runner_v62..v71.py` |
| السجل الورقي | `results/v60/paper/replay_trades.csv` (10 صفقات replay) | `results/paper_trades_log.csv` (26 صفقة) |
| الحالة | **المجمد `v60-final`** (RB) | مسار بحثي مستقل، لا علاقة له بقرار v60-final |

لا يوجد أي خلط بينهما في الكتب المجمدة: كل كتب `phase24b/x2__*.csv` هي Halal Spot long-only حصراً.

---

## Task 2 — جرد الشموع وبيانات السوق

### 2.1 النطاق والمنهجية

تم فحص كل ملف شموع/OHLCV في المستودع (`.csv.gz`، `.parquet`، `.feather`، `.db`، `.json`) عبر stdlib فقط (`gzip`/`csv`/`hashlib`) — بدون `numpy`/`pandas` (غير متوفرين في الحاوية). النتيجة: **1,121 ملفاً** (1,120 `.csv.gz` + ملف واحد `btc-1h.json`)، **565 SHA256 فريداً** (تكرارات متطابقة عبر المجلدات الثلاثة). الجرد الكامل في `recon/RECON-01/candle_inventory.csv` (مطابق لـ `candle_inventory_full.csv`، SHA `1a2ba7e4bfd010d4...`).

الأعمدة: `path, size_bytes, format, columns, symbol, timeframe, first_timestamp, last_timestamp, row_count, sha256, total_gaps, top10_longest_gaps`.

### 2.2 ملخص المجموعات (40 مجموعة رمز/مجلد)

| المجلد | الرمز | الإطار | ملفات | الحجم الكلي | الصفوف | المدى الزمني | فجوات |
|---|---|---|---|---|---|---|---|
| `بوت الاستثمار/data/BTCUSD_5m` (+ نسختان متطابقتان في `halal_spot/data` و`smc_v4_multisleeve_package/data`) | BTCUSD | 5m | 8 × 3 | 15,448,777 × 3 | 827,186 | 2019-01-01 → 2026-11-14 | 21 لكل نسخة |
| `بوت الاستثمار/data/binance_5m` (+ نسخة متطابقة في `halal_spot/data`) | ADA/AVAX/BNB/BTC/ETH/LINK/SOL/XRP USDT | 5m | 47 × 8 × 2 | 5.4–8.7 MB لكل عملة × 2 | 409,232 لكل عملة | 2023-01-01 → 2026-11-21 | 1 لكل عملة |
| `بوت الاستثمار/data/XAUUSD_1m_histdata` (+ نسختان) | XAUUSD | 1m | 82 × 3 | 28,301,199 × 3 | 2,360,931 | 2020-01-01 → 2026-10-16 | 2,707 لكل نسخة |
| `smc_v4_multisleeve_package/data/NSXUSD_1m_histdata` | NSXUSD | 1m | 82 | 33,204,252 | 2,277,180 | 2020-01-01 → 2026-10-16 | 2,571 |
| `results/v60/oracle/h1_cache` (legacy) | 8 عملات | 1h | 8 | ~1.3 MB | 34,103 لكل عملة | 2023-01-01 → 2026-11-22 | 1 لكل عملة |
| `results/v60/oracle/h1_cache` (parquet) | 8 عملات | 1h | 8 | ~1.3 MB | 19,920–35,006 | 2019/2020 → 2023-01-01 | 9–19 لكل عملة |
| `project/.../btc-1h.json` | BTC (fixture اصطناعي) | 1h | 1 | 58,438 | 1,000 | طوابع مستقبلية `1780473600000..1784070000000` | 0 |

**تفاصيل مهمة:**

- `binance_5m`: كل عملة 409,232 صفاً، فجوة وحيدة `2023-03-24 12:35→14:00` (16 شمعة). المجلدان `بوت الاستثمار/data/binance_5m` و`halal_spot/data/binance_5m` متطابقان SHA256 بالكامل (bundle_sha متطابق لكل عملة).
- `BTCUSD_5m`: 827,186 صفاً، 21 فجوة داخل الملفات. الأطول: `2019-05-15` (120 شمعة)، `2019-08-15` (96)، `2019-03-12` (72)، `2020-02-19` (70)، `2021-04-25` (56)، `2021-08-13` (54). النسخ الثلاث متطابقة SHA256 (`bundle_sha=126a35af5bfdc451`).
- `XAUUSD_1m_histdata` / `NSXUSD_1m_histdata`: فجوات عطلة نهاية الأسبوع متوقعة (2,500+ فجوة لكل مجموعة) — ليست عيباً، بل طبيعة بيانات 1m على مدار الساعة مع إغلاقات السوق.
- `oracle/h1_cache`: 16 ملفاً (`*_parquet.csv.gz` حتى 2023-01-01 + `*_legacy.csv.gz` من 2023-01-01). AVAX/SOL parquet يبدأ متأخراً (2020-09 / 2020-08) — يعكس تاريخ الإدراج.
- `btc-1h.json`: fixture اختبار اصطناعي بطوابع مستقبلية، ليس بيانات سوق حقيقية. SHA `3caf83d30aabaebd87100ff4e96ff4b2dc9bc51f64cbc08e4d940b551f334290`.
- `phase24a_touch_depth.csv` **ليس** ملف شموع (جدول عمق صفقات 973 صفاً، تطابق اسمي فقط عبر أسماء أعمدة مثل `touch_bar_open`).

**لا توجد محلياً** ملفات `.parquet` / `.feather` / `.db` للشموع. ملفات `data/binance_5m_v60/*.parquet` (2019–2022) **gitignored** (`بوت الاستثمار/data/binance_5m_v60/` في `.gitignore`) وغائبة محلياً — موجودة فقط على فرع `data-v60` البعيد (25 parquet: 8 أساسية + 14 مرشحاً + LUNA/FTT/SRM).

### 2.3 سكربتات الجلب/البناء

| السكربت | الدور |
|---|---|
| `بوت الاستثمار/v60_lab/fetch_history.py` | جالب V60 الرسمي (GitHub Actions `fetch_v60_data.yml`): Binance Vision monthly zips → `data/binance_5m_v60/<SYM>_5m.parquet` (Datetime UTC ms + OHLCV float32، zstd). الأساسي 8: 2019–2022. المرشحون 14: 2021–2026. لا interpolation. 404 = تخطي + تسجيل. |
| `بوت الاستثمار/fetch_binance_5m.py` + `halal_spot/fetch_binance_5m.py` | جالبا `.csv.gz` الشهريين (2023–2026) |
| `build_5m_from_1m.py` | بناء 5m من 1m (XAUUSD/NSXUSD) |
| `fetch_nov_dec_data.py` | جلب نوفمبر/ديسمبر |
| `complete_universe.py`, `data_audit.py` | إكمال الكون وتدقيق البيانات |

### 2.4 حالة فرع `data-v60` البعيد

- SHA: `a9ca10bf92ae6d28a3eadd3270777e153af1e417`
- المحتوى: `SHA256.txt` + `audit.txt` + `fetch_stats.json` + `listing_first_candle.json` + `binance_5m_v60/` (25 parquet) + نسخة مكررة تحت `بوت الاستثمار/data/binance_5m_v60/` (25 parquet).
- العملات: ADA, ALGO, APT, ARB, ATOM, AVAX, BCH, BNB, BTC, DOT, ETC, ETH, FIL, FTT, HBAR, INJ, LINK, LTC, LUNA, NEAR, OP, SOL, SRM, XLM, XRP.
- **لا يمكن التحقق محلياً من SHA256 هذه الملفات** (غير موجودة في الـ clone) — التحقق يتطلب `git fetch origin data-v60` أو تنزيلها عبر API.

---

## Task 3 — إعداد البطل `x2_s3fast24` وميكانيكا المحرك

### 3.1 كل مواضع `x2_s3fast24` / `x2_s3_fast24`

الاسم المجمّد في V60 هو **`x2_s3fast24`** (بدون underscore)، بينما اسم الذراع الأصلي في V58 هو **`x2_s3_fast24`** (مع underscore). المواضع الرئيسية:

- `بوت الاستثمار/v60_lab/engine_v60.py:255-284` — تعريف `_x2_globals()` و`CONFIG_X2_S3FAST24`.
- `بوت الاستثمار/lab_v58_tournament.py:18-35` — تعريف `ARMS` و`apply58()`.
- `بوت الاستثمار/lab_v37_anti_fragile.py:74-89` — قاموس `SHIPPED` الأساسي.
- `بوت الاستثمار/results/v58_engine/x2_s3_fast24__*.csv/json` — الكتب المحفوظة (5 نوافذ W1/W2/OLD7/MOD_Y1/MOD_Y2، 973 صفقة).
- `بوت الاستثمار/results/REPORT_AR_v58.md` — جدول الذراع (+536.48$، PF 2.09).
- `بوت الاستثمار/results/v60/FINAL_REPORT.md` + `trials.csv` — RB reference.
- 6 سكربتات forensics في `بوت الاستثمار/lab_spot_*.py` تقرأ كتاب V58 المحفوظ.
- `بوت الاستثمار/v60_lab/run_24b.py`, `run_cell.py`, `paper_trader.py` — تشغيل RB.

الإعداد الكامل في `recon/RECON-01/champion_config.txt`، والمقتطفات الحرفية في `recon/RECON-01/code_extracts.md`.

### 3.2 الإعداد المجمد (ملخص — التفاصيل في `champion_config.txt`)

```python
# engine_v60.py:258-284
def _x2_globals():
    g = dict(L37.SHIPPED)  # CAPITAL=100, ALLOC_MODE="slot", SLOTS=1, FULL_100_DEPLOY=True, ...
    g.update({
        "CAPITAL": 100.0, "FULL_100_DEPLOY": True, "MAX_OPEN_POSITIONS": 1,
        "V43_POST3R_MODE": "off", "V44_*": "off", "V45_BRAIN_MODE": "off",
        "V46_BRAIN_MODE": "off", "V47_MODE": "off", "V48_MODE": "off", "V49_MODE": "off",
        "V50_MODE": "p1_knife", "V50_X": -0.25, "V50_SHIELD_X": -0.30, "V50_KNIFE_X": -0.65,
        "V49_CAP": 4.0, "V49_BOX_HOURS": 24.0, "V49_BOX_TOL": 0.0025,
        "V48_X": -0.20, "V47_X1": 1.0, "V47_X2": 1.5, "V47_RAISE_AT": 4.0, "V47_COOLDOWN_H": 8.0,
        "SLIPPAGE_BPS": 0.0, "EXIT_SLIPPAGE_BPS": 0.0,
        "V52_MODE": "m5_kz", "V52_DEPTH": 0.35,
        "V53_MODE": "off", "V54_MODE": "off", "V55_MODE": "off", "V56_MODE": "off",
        "V57_MODE": "u1_stop_streak", "V58_MODE": "x2_s3_fast24",
    })
    return g

CONFIG_X2_S3FAST24 = {"capital": 100.0, "warmup_days": 60, "fee_bps": 10,
                      "slippage_bps": 0, "fill_model": "touch",
                      "engine_globals": _x2_globals()}
```

**تجاوز RB التنفيذي** (`run_24b.py` / `run_cell.py` / `paper_trader.py`):
```python
cfg.update(fill_model="through_1bp", slippage_bps=2, fee_bps=10, capital=100.0, warmup_days=60)
# أي: SLIPPAGE_BPS=2.0, EXIT_SLIPPAGE_BPS=2.0, FEE=0.0010
```

### 3.3 إجابات الأسئلة المعمارية

**Q1 — آلة حالة الدخول (Entry State Machine):**
`ICT3RBrain` في `strategy_v36_ict_champion.py` (~سطور 2300–2600). التسلسل: `WAIT_ANCHOR` (انتظار sweep حقيقي على BlueBox في حالة `BOS_CONTINUATION` فقط، سطر 2378) → `WAIT_BOS` (انتظار BOS صاعد 4H) → اختيار زوج (Green + Yellow_B) نشط ضمن نافذة `hi/lo` مع شرط `fresh_ok` (لا إعادة دخول قبل `last_loss_time`، سطر 2528) → حساب `entry = min(g.y_top, y.y_bottom)` (سطر 2545) مع سقف PurpleBox.mid (سطر 2553، assert سطر 2556) ورفض Premium OB (سطر 2558) → `stop = min(g.y_bottom, sweep_low)` مع سقف `STOP_CAP` (سطر 2564) → انتظار `_seek_fill` (سطور 3084–3131). `ENTRY_BRAIN="sniper"` (سطر 405) — مسار CISD `dual` غير نشط. `ENTRY_LEVEL="seam"` (سطر 249)، `ENTRY_ARM="seam"` (سطر 296).

**Q2 — `V52_DEPTH=0.35` ماذا يفعل؟**
في `_seek_fill` (سطر 3095): `_v52_lvl = min(s.order_px, s.green.y_top - 0.35 * s.green.height)` بشرط `_lim > s.order_stop`. أي أن سعر الـ limit يُخفض إلى 35% داخل الصندوق الأخضر (أعمق من الـ seam) — دخول أرخص لكن أصعب تعبئة. يُستخدم أيضاً في monkey-patch `engine_v60.py:132` لحساب `lvl` قبل اختبار `through_1bp`. القيمة `0.35` ثابتة في `_x2_globals()` و`apply58()`.

**Q3 — `through_1bp` monkey-patch وسعر التعبئة:**
`engine_v60.py:107-156` يستبدل `_seek_fill` فقط لتغيير شرط اللمس `l > _v52_lvl` إلى `l <= lvl * (1 - 0.0001)` (سطر 137). عند الفشل مع `l <= lvl` يعدّ الشمعة مرفوضة (`v60_fill_rejected_through_1bp`) مع السماح بـ structure-death (`c < order_stop` → تفويض للأصل). **سعر التعبئة هو سعر الـ limit المرتكز نفسه** (`fill_px = _v52_lvl` في الأصل، سطور 3084–3131) — لا يوجد تحسين سعري ولا market-fill. التعبئة تخطّي `00:00..04:00 UTC` عبر `m5_kz`.

**Q4 — لماذا `exec_tf` فيه `5min, 15min, 30min, 1h`؟**
لأن `EXEC_FRAMES = ("5min", "15min", "30min", "1h")` (سطر 193) — **ليس** `("15min","1h")`. `MANAGE_5M=False` و`LOCK_MODE="trail"` (سطر 193 وما حوله). الكتب المجمدة تؤكد التوزيع: IS (242/130/89/49)، B_open (380/172/93/63)، OOS_C (491/220/152/86). أي افتراض بأن التنفيذ 15m/1h فقط **خاطئ**.

**Q5 — التحجيم (Sizing):**
`SIZING="allcash"` (سطر 451) + `FULL_100_DEPLOY=True` + `ALLOC_MODE="slot"` + `SLOTS=1` + `MAX_OPEN_POSITIONS=1` (من `L37.SHIPPED`). الصيغة: `notional = pool.cash / (1 + COST)` — كل الكاش في مقعد واحد. `SLOT_DEPLOY_PCT=1.0` (سطر 793). لا يوجد risk-sizing في RB (فرضية H4 مرفوضة).

**Q6 — الخروجات و`EXIT_SLIP_REASONS`:**
`EXIT_SLIP_REASONS` (سطور 559–572) تشمل كل مخارج الوقف/الحماية: `STOP_BLUE, EMERGENCY_STOP, BREAKEVEN, SHIELD_BE, STRUCT_PROFIT, PROFIT_FLOOR_3R, V50_FLOOR_EXEC, V50_KNIFE_SCRATCH` وغيرها. **تستثني** `TARGET_REJECTION` و`END_OF_DATA`. الكتب الفعلية تحتوي فقط 8 أسباب: `STOP_BLUE, BREAKEVEN, V50_KNIFE_SCRATCH, V50_FLOOR_EXEC, EMERGENCY_STOP, STRUCT_PROFIT, TARGET_REJECTION, SHIELD_BE` (انظر Task 4).

**Q7 — محاسبة الانزلاق (Double Slippage):**
تحت RB (`slippage_bps=2`): `COST = 0.001 + 0.0002 = 0.0012` (12 bps) تُخصم على **الدخول والخروج معاً** (سطور 5178، 3403، 3919) — بما فيها الدخول الـ limit المرتكز (غير واقعي نظرياً). **إضافةً** إلى ذلك `EXIT_SLIP = 0.0002` (سطور 3916–3917) يخصم `px *= (1 - 0.0002)` على `EXIT_SLIP_REASONS`. النتيجة: **26 bps ذهاباً وإياباً** على مخارج الوقف (20 bps رسوم + 6 bps انزلاق) بدل 24 bps، و2 bps انزلاق دخول على أوامر limit سلبية. هذا **ازدواج محاسبي** موثق في `code_extracts.md` — متحفظ (يقلل العائد) لكنه غير دقيق اقتصادياً.

**Q8 — `V57`/`V58` streak و24h box cooldown:**
`V57_MODE="u1_stop_streak"` (سطور 3961–3977): فقط وقف حقيقي (`STOP_BLUE`/`EMERGENCY_STOP` أو `R < -0.80`) يزيد `streak`؛ `R > 0.05` يصفّره؛ خدوش P1/knife لا تزيد. `V58_MODE="x2_s3_fast24"` (سطور 3102–3119): `_cd_h = 24.0` يقصّ قائمة `_v49_cooled` إلى 24 ساعة، والسطر 3113 يتحقق أيضاً من `<= V49_BOX_HOURS` (وهو 24.0 في `_x2_globals()` — متطابق صدفة). **ثغرة دقيقة:** في `s3_unfreeze` حيث `_cd_h=48.0`، كان `V49_BOX_HOURS=24.0` يقطع التبريد إلى 24 ساعة بصمت. في `x2_s3_fast24` لا أثر عملي لأن القيمتين متساويتان.

**Q9 — Long-only / الشريعة:**
مؤكد. `config_v60.json`: `spot_only=true, long_only=true, leverage=1.0, no_short=true, no_interest_overnight=true`. `universe_v1.json` يكرر نفس القيود. المحرك لا يحتوي أي مسار short في وضع V60. `MIN_R=3.0`, `LOCK_R=3.0`, `STRUCT_TRAIL=True`, `TRAIL_LENS_PRE="struct4h"`, `SHIELD_RULE_V30="MID|BOS"`, `CTX_GATE=True`, `STOP_CAP=True`, `RISK_FLOOR_PCT=0.10` — كلها موروثة من `strategy_v36_ict_champion.py` (التفاصيل في `champion_config.txt` §6).

**Q10 — سجلات الإدراك/الظل (Perception/Shadow Logs):**
**لا يوجد أي سجل perception/shadow لـ Halal Spot.** `AUDIT2.md` §1.5 يوثق الغياب صراحة. الموجود فقط: `results/v60/audit/*.csv` (تدقيقات صيغ)، `causality_v2/` (اختبارات سببية)، و`paper/` (replay). لا يوجد `shadow_log.csv` أو ما شابه.

---

## Task 4 — الكتب المجمدة والنتائج

### 4.1 الكتب الثلاثة المجمدة (SHA256 متطابقة)

| الملف في `recon/RECON-01/` | المصدر | SHA256 الكامل | الصفوف | الأعمدة |
|---|---|---|---|---|
| `books_IS.csv` | `phase24b/x2__IS__through_1bp__s2__f10.0.csv` | `60897e05ba71d68460e3500ef661a50ca5ea7e9c6f2d814d22790dc9e37eb68a` | 510 | 84 |
| `books_B_open.csv` | `phase24b/x2__B_open__through_1bp__s2__f10.0.csv` | `2560244cd6a96465c3558b46195f85bd8ee148430662bb6379c0082c53eb3b6f` | 708 | 84 |
| `books_OOS_C.csv` | `phase24b/x2__OOS_C__through_1bp__s2__f10.0.csv` | `40df499d1edda565ff55bc0a3e68ce0731e50014100f7692db07b837c788bd15` | 949 | 84 |
| `books_OOS_A_companion.csv` | `phase24b/x2__OOS_A__through_1bp__s2__f10.0.csv` | `df9ca6cb62820c44b83aece28ed67cc1139b412c11bef4c8d63f893204cb7b82` | 429 | 84 |
| `books_B_open_touch_s0_companion.csv` | `phase24b/x2__B_open__touch__s0__f10.0.csv` | `08bf58ea6b3e307790b780c848b0bf0d041cf3505a5ba6875db97b3842897cf4` | 756 | 84 |

التحقق: `sha256sum` متطابق بين المصدر والنسخة لكل ملف (تم فحصه برمجياً).

### 4.2 حدود التاريخ والتوزيعات

| الكتاب | `entry_time` | `exit_time` | `exit_reason` (الأكثر تكراراً) | `exec_tf` | `class` |
|---|---|---|---|---|---|
| IS (510) | 2023-01-03 → 2024-12-27 | 2023-01-03 → 2024-12-29 | STOP_BLUE 209، BREAKEVEN 203، V50_KNIFE_SCRATCH 32، V50_FLOOR_EXEC 21، EMERGENCY_STOP 18، STRUCT_PROFIT 14، TARGET_REJECTION 11، SHIELD_BE 2 | 5min 242، 15min 130، 30min 89، 1h 49 | LOSS 245، BE 203، WIN 46، SWIN 16 |
| B_open (708) | 2019-01-03 → 2021-12-29 | 2019-01-03 → 2021-12-29 | STOP_BLUE 304، BREAKEVEN 272، EMERGENCY_STOP 35، V50_KNIFE_SCRATCH 33، V50_FLOOR_EXEC 32، STRUCT_PROFIT 13، TARGET_REJECTION 13، SHIELD_BE 6 | 5min 380، 15min 172، 30min 93، 1h 63 | LOSS 367، BE 272، WIN 54، SWIN 15 |
| OOS_C (949) | 2023-01-03 → 2026-11-20 | 2023-01-03 → 2026-11-20 | STOP_BLUE 399، BREAKEVEN 362، V50_KNIFE_SCRATCH 71، V50_FLOOR_EXEC 42، EMERGENCY_STOP 35، TARGET_REJECTION 19، STRUCT_PROFIT 19، SHIELD_BE 2 | 5min 491، 15min 220، 30min 152، 1h 86 | LOSS 479، BE 362، WIN 86، SWIN 22 |
| OOS_A (429) | 2025-01-01 → 2026-11-20 | 2025-01-01 → 2026-11-20 | STOP_BLUE 186، BREAKEVEN 156، V50_KNIFE_SCRATCH 36، V50_FLOOR_EXEC 22، EMERGENCY_STOP 17، TARGET_REJECTION 8، STRUCT_PROFIT 4 | 5min 244، 15min 93، 30min 58، 1h 34 | LOSS 227، BE 156، WIN 41، SWIN 5 |

**ملاحظات:**
- رموز B_open تحمل لاحقة `*_5m_5m` (مثل `ADAUSDT_5m_5m`) — artefact من محمّل parquet (اسم الملف + لاحقة الإطار)، وليس رمزاً مختلفاً.
- عمود `struct_trail_R` في OOS_A يقع في الموضع 73 بدل 84 حسب الصفقة الأولى التي ملأت المفتاح — اختلاف ترتيب أعمدة ناتج عن `DictWriter` ديناميكي، لا يؤثر على القيم.
- المقاييس (`metrics_partial_B_open_IS_OOS_A_OOS_C_f10.csv`): B_open final $422.09 (Calmar 2.25)، IS $244.94 (2.88)، OOS_A $216.12 (3.41)، OOS_C $468.66 (2.46). المتفائل touch/slip0 على B_open: $161.75 (n=756) — **أدنى** من RB رغم انزلاق صفري (لأن touch يملأ صفقات أسوأ).

### 4.3 `trials.csv` (47 صفاً)

- SHA: `83b4c45472c4119bace42d61dbe4f99704b3a5f9cf1551b1f4f3d3f8f7e7c0a9` (متطابق مع المصدر).
- الأحكام: REJECTED 20، registered 14، reference 5، PASS sec9 2 (SEALED_final + pess)، CI JOB FAILED 1 (H8_Bopen)، CONTROL 1 (V61_A)، فارغ 3.
- النوافذ: REGISTERED 14، B_open 8، OOS_C 7، IS 6، B_sealed 2، OOS_A 1.
- RB الأربعة مرجعية (reference). كل الفرضيات C1a/E1/H1/H4/H8 مرفوضة. SEALED_final: n=249، final $96.88 (-3.12%)، maxDD 26.0% — PASS sec9 (خسارة ≤40% وmaxDD ≤2× baseline).

### 4.4 `paper/` (Halal Spot replay) مقابل `paper_trades_log.csv` (فيوتشر)

| الوجه | `results/v60/paper/replay_trades.csv` | `results/paper_trades_log.csv` |
|---|---|---|
| النوع | Halal Spot replay (نفس محرك V60) | Futures paper (محرك V59+) |
| الصفقات | 10 (2024-11-01 → 2024-11-11) | 26 (2026-11-02) |
| الأعمدة | 84 عموداً كاملة (نفس الكتب) | 11 عموداً مختصرة (`entry_time, exit_time, symbol, side, grade, lev, entry_px, sl_px, exit_px, exit_reason, pnl`) |
| الاتجاه | long فقط | LONG فقط في العينة (لكن المحرك يدعم SHORT) |
| الغرض | إثبات أن المحرك يعمل على بيانات حية متأخرة | سجل فيوتشر ورقي مستقل |

لا علاقة بينهما — لا تقارن أداءً بينهما.

### 4.5 ما بعد التجميد: `v61` / `v62`

- `results/v61/control__IS.csv`: 510 صفوف — **مطابق لـ RB على IS صفقةً بصفقة** (510/510، final $244.94). يثبت أن إصلاحات Phase-3 لم تغيّر السلوك.
- `results/v62/e1_k0.20__IS__through_1bp__s2.csv`: 721 صفقة (720 + header)، final $529.54، Calmar(CAGR) 4.97، maxDD 26.18%، R≥10 = 24. نقطة تفتيش Phase1.5 — **ليست** مرشحاً نهائياً (لم تُختبر على B_open/OOS_C بعد في هذا الـ clone).
- `trials.csv` يسجل `V61_A/C/B` و`V62_E1_KGRID_IS` كـ REGISTERED/CONTROL قبل التشغيل (التزام منهجي).

---

## Task 5 — النوافذ المختومة والنسب Git

### 5.1 `guard.py` و`B_sealed` (2022)

```python
# بوت الاستثمار/v60_lab/guard.py (22 سطراً)
B_SEALED = (pd.Timestamp("2022-01-01", tz="UTC"),
            pd.Timestamp("2022-12-31 23:59:59", tz="UTC"))
class SealedWindowError(RuntimeError): pass
def check_window(config, t0, t1):
    # أي تقاطع مع B_sealed يرفع SealedWindowError ما لم config['unseal_B'] is True
```

- `universe_v1.json` (تعديل Phase 2.0): `B_open` = 2019–2021 (قرارات القبول/الرفض)، `B_sealed` = 2022 (مختوم حتى أمر المالك في Phase 5)، `OOS_A` = 2025–2026 (معلوماتي ملوث — لا يدخل أي قرار)، نوافذ القرار = `B_open` + `OOS_C`.
- `config_v60.json` (Phase-0): IS 2023–2024، OOS_A 2025–2026، OOS_B 2019–2022، OOS_C 2023–2026. Warmup 60 يوماً قبل كل نافذة.
- التشغيلة المختومة الوحيدة: `SEALED_final` (n=249، $96.88، -3.12%) + توأمها المتشائم `SEALED_final_pess` (n=303، $91.46). بعدها أُعيد الختم.

### 5.2 تسجيل `OOS_D`

`results/v60/OOS_D_REGISTRATION.md` — مسجل **قبل** أي تشغيل: LUNAUSDT (انهيار مايو 2022)، FTTUSDT (انهيار نوفمبر 2022)، SRMUSDT (شُطب). الغرض: سلوك المحرك على أصول منهارة/مشطوبة، **ليس** الربح. الجلب عبر نفس workflow `fetch_v60_data.yml` إلى `data-v60`. لم يُشغَّل بعد في هذا الـ clone (لا توجد كتب OOS_D محلياً).

### 5.3 الـ clone الضحل مقابل البعيد

- المحلي: **shallow clone** (`git rev-parse --is-shallow-repository` = `true`، سطر واحد في `.git/shallow`، `git log` = commit واحد `02cbea5`). لا يمكن `git log` عبر التاريخ المحلي.
- البعيد `v60-final` = `2066078` (رسالة: `H1 rejected (B_open collapse), B_sealed PASS sec9 (loss 3.1%, maxDD 26.0%), FINAL=RB frozen`).
- المقارنة `2066078...02cbea5`: **ahead_by=16، behind_by=0** (16 commitاً بعد التجميد على هذا الفرع).
- الـ 16 commitاً (الأحدث أولاً): `02cbea5` (v62 checkpoint) → `af92e17` (run_v62 + parquet محلي) → `4f363c3` (دمج + V61 control) → `ac23140` (استعادة شجرة v60-final + AUDIT2 + run_v61) → `5aad819` (Cognitive Brain PoC v2) → `dd749e0` (MIZAN V0.1) → `392b5e0` (FIDELITY AUDIT) → `c373992` → `4a01d2b` → `de7adc6` → `b53b343` (fidelity audit) → `571f9b7` (DUAL_FREQ run) → `8b3aea3` → `9debf34` (M_Harvest) → `08d0253` (التقرير الكامل) → `e37af39` (FINAL_REPORT).
- `main` البعيد: `431c7f7` (Merge PR #5) — تاريخ مختلف (بحث Huddleston + halal_spot مدمجان)، ليس سلفاً مباشراً لـ `02cbea5` في هذا الـ clone الضحل.
- `data-v60` و`results-v60` (انظر 2.4 و5.4) غير موجودين محلياً كفروع — فقط عبر GitHub API.

### 5.4 فرع `results-v60` البعيد

- SHA: `a15790ba4c6885eb9254b38ac04f3fa424a8a0c6`
- المحتوى: 44 ملفاً (C1A/E1/H1/H4/H8/MX/D1/DLY/SEALED) — **مطابق** لمجلد `cells/` المحلي (نفس الأسماء). لا يحتوي `phase24b/` ولا `trials.csv` ولا التقارير — فقط كتب الخلايا.

---

## Task 6 — ملخص التحقق

| الفحص | النتيجة |
|---|---|
| `git status --short` | `?? recon/` فقط — **صفر ملف متعقّب معدل** |
| `git status --ignored` | `?? recon/` + `!! __pycache__/` (متجاهل) |
| كل ملفات `recon/RECON-01/` غير فارغة | نعم (15 ملفاً، 4.5 MB) |
| SHA256 الكتب الثلاثة | متطابقة مع `phase24b/` (تم التحقق برمجياً) |
| SHA256 `trials.csv` | متطابق (`83b4c454...`) |
| `candle_inventory.csv` = `candle_inventory_full.csv` | متطابقان (`1a2ba7e4...`) |
| صفر backtest | نعم — قراءة فقط عبر stdlib |
| صفر commit/push | نعم |

---

## ثغرات وتناقضات

1. **ازدواج الانزلاق (Double Slippage) في RB:** `COST` يخصم 2 bps على الدخول الـ limit المرتكز **و** `EXIT_SLIP` يخصم 2 bps إضافية على مخارج الوقف → 26 bps ذهاباً وإياباً بدل 24 bps. متحفظ لكنه غير دقيق؛ أي مقارنة بـ `touch/slip0` يجب أن تراعي هذا.
2. **اقتران `V49_BOX_HOURS` الخفي:** في `s3_unfreeze` كان `_cd_h=48.0` يُقطع بصمت إلى 24 ساعة عبر `V49_BOX_HOURS=24.0` (سطر 3113). لا أثر في `x2_s3_fast24` (القيمتان 24.0)، لكنه فخ لأي ذراع مستقبلي بـ cooldown مختلف.
3. **`exec_tf` بأربع قيم لا قيمتين:** أي توثيق يفترض `15min/1h` فقط خاطئ — المحرك ينتج `5min/15min/30min/1h` (الأكثر تكراراً 5min). التحليلات التي تفترض إطارين فقط ستخطئ في التوزيع.
4. **لاحقة `*_5m_5m` في B_open:** artefact محمّل parquet — يجب تطبيع الرموز قبل أي join مع IS/OOS_C، وإلا ستفشل المطابقة.
5. **ترتيب أعمدة غير مستقر (`struct_trail_R`):** موضع العمود يختلف بين الكتب حسب أول صفقة ملأت المفتاح. أي كود يعتمد على موضع العمود (وليس اسمه) هش.
6. **بيانات 2019–2022 غائبة محلياً:** `data/binance_5m_v60/*.parquet` gitignored وغير موجودة في الـ clone. إعادة إنتاج B_open/B_sealed تتطلب جلب `data-v60` البعيد — لا يمكن التحقق من SHA256 محلياً.
7. **Clone ضحل (shallow):** سجل Git المحلي commit واحد فقط. أي تحليل lineage يتطلب GitHub API — لا تعتمد على `git log` المحلي.
8. **لا سجلات perception/shadow:** لا يوجد أي `shadow_log` لـ Halal Spot. أي ادعاء بوجود مراقبة ظل حية غير موثق.
9. **`btc-1h.json` بطوابع مستقبلية:** fixture اصطناعي — يجب استبعاده من أي جرد سوق حقيقي (مستبعد أصلاً من الكتب).
10. **فجوات `BTCUSD_5m` المبكرة (2019–2021):** 21 فجوة حتى 120 شمعة. سياسة `delete, never interpolate` مطبقة، لكن أي warmup 60 يوماً يمتد عبر فجوة قد ينتج مؤشرات ناقصة — موثق في `data_audit.py` لكن لم يُكمَّم أثره على RB.
11. **هشاشة الذيل (Tail Fragility):** حذف أفضل 10 صفقات يقلب B_open وOOS_C إلى خسارة (موثق في `FINAL_REPORT.md` §9). النتيجة محمولة على ذيل نادر — ليست ثغرة كود، لكنها ثغرة استنتاج إن قُرئت الأرقام بلا سياق.
12. **مساران V60 متوازيان بنفس الرقم:** `v60_lab` (Spot) و`lab_v60_futures.py` / `REPORT_AR_v60.md` (Futures) — نفس رقم الإصدار لمعنيين مختلفين. أي مرجع لـ "v60" بدون تحديد المسار ملتبس.
13. **`results-v60` البعيد ناقص:** يحتوي الخلايا فقط (44 ملفاً) — لا `phase24b/` ولا `trials.csv`. الاعتماد عليه وحده لا يعيد إنتاج RB.
14. **تأخر AVAX/SOL parquet:** يبدأ 2020-08/09 بدل 2019 — يعكس الإدراج، لكنه يعني أن B_open لـ AVAX/SOL أقصر فعلياً. لم يُوثَّق كقيد في `FINAL_REPORT.md`.
15. **`OOS_A` ملوث ومعلوماتي:** لا يدخل أي قرار قبول/رفض (حسب `universe_v1.json`). أي استخدام له في الاختيار = تلوث منهجي.

---

*انتهى تقرير RECON-01. كل المخرجات في `recon/RECON-01/` — لم يُعدَّل أي ملف متعقّب.*
