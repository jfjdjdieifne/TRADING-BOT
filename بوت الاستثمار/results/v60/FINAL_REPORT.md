# FINAL REPORT — v60

> **تحذير تحيّز البقاء: كل عملات الاختبار نجت إلى 2026**

## ١) ملخص من ١٠ أسطر
1. الإعداد النهائي v60-final: RB (x2_s3fast24, دون أي فرضية مقبولة) — spot, long-only, leverage 1.0.
2. RB على B_open (n=708, through_1bp, slip2, fee10): final $422.09, Calmar 2.25.
3. RB على OOS_C (n=949, through_1bp, slip2, fee10): final $468.66, Calmar 2.46.
4. شجرة القرار: الفرع A (RB CAGR>0 و Calmar>0.5 على النافذتين).
5. C1a (مختارة على IS عند 2.5/0.50, Calmar IS 5.53) انهارت على B_open: Calmar 0.73 وكسر قانون الذيل الذهبي — مرفوضة.
6. E1 k=0.30 رُفضت رغم Calmar أعلى: maxDD تجاوز حدّ +3 نقاط على النافذتين (السبب 4).
7. H4 وH8 رُفضتا (Calmar أدنى من RB على النافذتين). E2/H2/H3/H5/H6/H7/H9: السبب 5.
8. الإعداد النهائي على B_open: Calmar 2.25، وعلى OOS_C: Calmar 2.46 (through_1bp, slip2, fee10).
9. الهشاشة ثابتة: حذف أفضل 10 صفقات يقلب النافذتين إلى خسارة؛ النتيجة محمولة على ذيل نادر.
10. مجموع التجارب المسجلة في trials.csv: 39. لا مال حقيقي قبل 60 يوم paper على الأقل (§11).

## ٢) التصحيحات
- انظر DECISIONS.md (D1–D14): كل غموض حُسم بالخيار الأكثر تحفظاً وسُجّل قبل التنفيذ.
- H1 أُعيد اختبارها على IS بعد اكتشاف أن FULL_100_DEPLOY كان يلغي أثر المقاعد (D13) — التصحيح داخل تعريف الفرضية المسجل، وعلى IS فقط.
- H4 عند 4%/6% كانت no-op حسابياً؛ القيمة المختارة 2% هي الوحيدة الرابطة (D14).

## ٣) المصالحة + RB + المعايير (Benchmarks)

| window | variant | fill | slip | fee | n_trades | final_equity | CAGR | geo_monthly | maxDD_pct | Calmar | median_monthly | p10_monthly | worst_month | best_month | months_ge0 | months_ge5 | months_ge10 | months_ge20 | months_ge50 | WR_pct | n_Rge5 | n_Rge10 | seat_occupancy_pct | n_months |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B_open | x2 | through_1bp | 2 | 10 | 708 | 422.09150866184575 | 61.61023873010596 | 4.0812276132876635 | 27.340900142584974 | 2.2534093028687296 | 0.5492678129059125 | -6.908762308256033 | -10.461764842322374 | 51.82208216115498 | 18 | 14 | 10 | 5 | 1 | 9.745762711864407 | 38 | 22 | 13.33935819381025 | 36 |
| IS | x2 | through_1bp | 2 | 10 | 510 | 244.93871537191998 | 56.505180544261854 | 3.8031963023990922 | 19.615196545667555 | 2.8806838826574115 | -1.6336365744695491 | -5.270241067360375 | -9.028652238283918 | 68.63819784500136 | 11 | 7 | 5 | 2 | 1 | 12.156862745098039 | 26 | 14 | 14.637557077625571 | 24 |
| OOS_A | x2 | through_1bp | 2 | 10 | 429 | 216.1243720905878 | 49.49547265652248 | 3.407570967653739 | 14.514227551062378 | 3.410134813057938 | 0.9426656997949312 | -3.734948258639814 | -5.211230410635769 | 26.214119626681875 | 13 | 8 | 5 | 2 | 0 | 10.722610722610723 | 29 | 13 | 14.948463865011144 | 23 |
| OOS_C | x2 | through_1bp | 2 | 10 | 949 | 468.6556215262792 | 48.34804560634991 | 3.3411965463690407 | 19.615196545667555 | 2.4648259574553504 | -0.11435771254407756 | -5.048905451874796 | -9.028652238283918 | 68.63819784500136 | 23 | 14 | 9 | 4 | 1 | 11.380400421496311 | 53 | 28 | 14.63265881346707 | 47 |
| B_open | x2 | touch | 0 | 10 | 756 | 161.75294446792975 | 17.386295791187223 | 1.3447953108427058 | 25.022205217318216 | 0.6948346734505209 | -0.01820575803026525 | -6.904656780153173 | -10.10614049958053 | 34.17025026708749 | 18 | 8 | 7 | 1 | 0 | 9.788359788359788 | 36 | 20 | 12.329718417047184 | 36 |

| config | window | n | fill | slip | fee | final$ | CAGR% | Calmar | maxDD% | median_mo% | p10_mo% | R>=5 | R>=10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RB x2 | IS | 510 | through_1bp | 2 | 10 | 244.94 | 56.51 | 2.88 | 19.62 | -1.63 | -5.27 | 26 | 14 |
| RB x2 | OOS_A | 429 | through_1bp | 2 | 10 | 216.12 | 49.50 | 3.41 | 14.51 | 0.94 | -3.73 | 29 | 13 |
| RB x2 | B_open | 708 | through_1bp | 2 | 10 | 422.09 | 61.61 | 2.25 | 27.34 | 0.55 | -6.91 | 38 | 22 |
| RB x2 | OOS_C | 949 | through_1bp | 2 | 10 | 468.66 | 48.35 | 2.46 | 19.62 | -0.11 | -5.05 | 53 | 28 |

Buy&Hold BTC والسلّة متساوية الأوزان (إعادة توازن شهرية): انظر diag/sec1_benchmarks.csv. على B_open وIS تتفوق المعايير السلبية على البوت بفارق كبير (سوق صاعد)؛ على OOS_C يتفوق البوت على BTC (Calmar 2.46 مقابل 0.82).

## ٤) قرار الشجرة

الفرع A: RB ‏B_open CAGR 61.61% وCalmar 2.25؛ OOS_C CAGR 48.35% وCalmar 2.46 — كلاهما موجب وفوق 0.5.

## ٥) جداول §3 (من الكتب فقط)

- §3.1 سنوياً: diag/sec31_yearly.csv — IS 2023 سالب (−7.54%)، 2024 +164.92%.
- §3.2 أفضل/أسوأ أشهر: diag/sec32_bestworst_months.csv — أفضل شهر IS ‏2024-11 (+68.64%) صفقة ADA واحدة R+56.1.
- §3.3 الخسائر حسب سبب الخروج×العملة×السنة: diag/sec33_by_*.csv — STOP_BLUE يهيمن على الخسائر؛ SOL سالب في كل النوافذ.
- §3.4 الانفجارات الفائتة: diag/sec34_explosions.csv — 105 أشهر-عملة ≥40%، دخلنا 91.
- §3.5 Drop-Top: diag/sec35_droptop.csv — حذف أفضل 5 يترك ~$105، حذف أفضل 10 يقلب كل نافذة إلى ≤$34 أو خسارة.
- §3.6 الانتقاء المعاكس على RB (B_open، كتب فقط): الفرق filled−missed = ‎+0.232R، CI95 ‏[−0.60, +0.95] (bootstrap 10000) — يعبر الصفر، لا قرار مبنياً عليه. diag/sec36_adverse_RB.csv
- §3.7 إطفاء التبريدة (D1، تشخيصي «ليست للقبول»): IS ‏Calmar 0.42 (n=670)، B_open ‏1.31 (n=869) — أسوأ من RB على النافذتين.

## ٦) C1a — الهضبة (§5)

| config | window | n | fill | slip | fee | final$ | CAGR% | Calmar | maxDD% | median_mo% | p10_mo% | R>=5 | R>=10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C1a t2.5/f0.3 | IS | 522 | through_1bp | 2 | 10 | 244.85 | 56.48 | 3.61 | 15.66 | -2.79 | -6.09 | 24 | 14 |
| C1a t2.5/f0.4 | IS | 536 | through_1bp | 2 | 10 | 273.67 | 65.43 | 4.65 | 14.07 | -1.79 | -6.22 | 27 | 15 |
| C1a t2.5/f0.5 | IS | 558 | through_1bp | 2 | 10 | 296.85 | 72.29 | 5.53 | 13.07 | -1.52 | -6.50 | 30 | 15 |
| C1a t2.5/f0.6 | IS | 556 | through_1bp | 2 | 10 | 282.55 | 68.09 | 4.50 | 15.14 | -1.94 | -5.54 | 28 | 14 |
| C1a t2.5/f0.75 | IS | 548 | through_1bp | 2 | 10 | 225.25 | 50.08 | 2.73 | 18.32 | -2.00 | -5.87 | 24 | 11 |
| C1a t3.0/f0.3 | IS | 525 | through_1bp | 2 | 10 | 279.13 | 67.07 | 4.15 | 16.16 | 0.02 | -5.80 | 26 | 15 |
| C1a t3.0/f0.4 | IS | 523 | through_1bp | 2 | 10 | 278.32 | 66.83 | 4.22 | 15.83 | -0.06 | -5.80 | 26 | 14 |
| C1a t3.0/f0.5 | IS | 551 | through_1bp | 2 | 10 | 284.52 | 68.68 | 4.98 | 13.79 | 0.17 | -5.17 | 29 | 14 |
| C1a t3.0/f0.6 | IS | 548 | through_1bp | 2 | 10 | 299.79 | 73.14 | 4.62 | 15.84 | -0.80 | -5.79 | 30 | 15 |
| C1a t3.0/f0.75 | IS | 543 | through_1bp | 2 | 10 | 188.07 | 37.14 | 2.03 | 18.27 | -0.72 | -5.42 | 25 | 12 |
| C1a t3.5/f0.3 | IS | 530 | through_1bp | 2 | 10 | 241.12 | 55.28 | 3.13 | 17.67 | -0.73 | -4.93 | 27 | 15 |
| C1a t3.5/f0.4 | IS | 541 | through_1bp | 2 | 10 | 234.46 | 53.12 | 3.36 | 15.83 | -0.92 | -5.44 | 26 | 14 |
| C1a t3.5/f0.5 | IS | 554 | through_1bp | 2 | 10 | 231.43 | 52.13 | 3.34 | 15.63 | -0.92 | -4.90 | 28 | 14 |
| C1a t3.5/f0.6 | IS | 545 | through_1bp | 2 | 10 | 220.52 | 48.50 | 2.93 | 16.56 | -0.92 | -5.30 | 26 | 13 |
| C1a t3.5/f0.75 | IS | 547 | through_1bp | 2 | 10 | 216.48 | 47.13 | 2.77 | 17.02 | -0.83 | -5.12 | 27 | 14 |
| C1a t2.5/f0.5 (مختارة) | B_open | 770 | through_1bp | 2 | 10 | 195.82 | 25.11 | 0.73 | 34.52 | -1.92 | -6.39 | 25 | 17 |
| C1a t2.5/f0.5 (مختارة) | OOS_C | 1024 | through_1bp | 2 | 10 | 494.78 | 50.42 | 2.41 | 20.94 | 0.35 | -5.59 | 53 | 28 |

الحكم: الهضبة فشلت على IS نفسها (الجيران 4.65 و4.50 < ‏85%×5.53=4.70)، وعلى B_open انهار Calmar إلى 0.73 وانكسر قانون الذيل الذهبي (R≥5: ‏25 مقابل 38، ‎−34%). C1a «عينة فقط» وتُحذف. السبب 8+3+1+2.

## ٧) جدول الفرضيات (§6/§7)

| id | H | params | window | fill | slip | fee | n_trades | final_equity | CAGR_pct | Calmar | maxDD_pct | n_Rge5 | n_Rge10 | looks_B_open | looks_OOS_C | verdict | reason |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RB_Bopen | RB | x2_s3fast24 | B_open | through_1bp | 2.0 | 10.0 | 708.0 | 422.09 | 61.61 | 2.25 | 27.34 | 38.0 | 22.0 | 1.0 | 0.0 | reference | nan |
| RB_IS | RB | x2_s3fast24 | IS | through_1bp | 2.0 | 10.0 | 510.0 | 244.94 | 56.5 | 2.88 | 19.62 | 26.0 | 14.0 | 1.0 | 0.0 | reference | nan |
| RB_OOS_A | RB | x2_s3fast24 | OOS_A | through_1bp | 2.0 | 10.0 | 429.0 | 216.12 | 49.5 | 3.41 | 14.51 | 29.0 | 13.0 | 1.0 | 0.0 | reference | informational only |
| RB_OOS_C | RB | x2_s3fast24 | OOS_C | through_1bp | 2.0 | 10.0 | 949.0 | 468.66 | 48.35 | 2.46 | 19.62 | 53.0 | 28.0 | 1.0 | 1.0 | reference | nan |
| OPT_Bopen_touch | REF-OPTIMISTIC | x2_s3fast24 | B_open | touch | 0.0 | 10.0 | 756.0 | 161.75 | nan | nan | nan | nan | nan | 1.0 | 1.0 | reference | optimistic ceiling only |
| E1_k010 | E1 | k=0.10 | REGISTERED | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | registered | nan |
| E1_k020 | E1 | k=0.20 | REGISTERED | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | registered | nan |
| E1_k030 | E1 | k=0.30 | REGISTERED | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | registered | nan |
| E2 | E2 | single 5m confirm | REGISTERED | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | registered | nan |
| C1A_GRID | C1a | floor{0.30,0.40,0.50,0.60,0.75}x trigger{2.5,3.0,3.5} | REGISTERED | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | registered | nan |
| H1_seats | H1 | seats{1,2,3} | REGISTERED | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | registered | nan |
| H2 | H2 | relative-strength ordering only | REGISTERED | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | registered | nan |
| H3 | H3 | risk-free pyramiding f{0.5,0.6,0.7} | REGISTERED | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | registered | nan |
| H4 | H4 | risk sizing {2,4,6}pct | REGISTERED | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | registered | nan |
| H5 | H5 | anti-martingale 1.0->0.6 at -10pct DD | REGISTERED | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | registered | nan |
| H6 | H6 | idle-cash 4H vol-contraction breakout <=30pct | REGISTERED | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | registered | nan |
| H7 | H7 | BTC 1D EMA100 regime 0.5x size only | REGISTERED | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | registered | nan |
| H8 | H8 | universe_v1 eligible expansion | REGISTERED | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | registered | nan |
| H9 | H9 | bear-market RSI bounce module <=30pct | REGISTERED | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | registered | nan |
| C1A_t2.5_f0.5_Bopen | C1a | trig2.5 floor0.5 (IS-best) | B_open | through_1bp | 2.0 | 10.0 | 770.0 | 195.8 | nan | 0.73 | 34.5 | 25.0 | 17.0 | 2.0 | 1.0 | REJECTED | 1,2,3,8 |
| C1A_t2.5_f0.5_OOSC | C1a | trig2.5 floor0.5 (IS-best) | OOS_C | through_1bp | 2.0 | 10.0 | 1024.0 | 494.8 | nan | 2.41 | 20.9 | 53.0 | 28.0 | 2.0 | 2.0 | REJECTED | 1 |
| E1_k030_Bopen | E1 | k=0.30 (IS-best) | B_open | through_1bp | 2.0 | 10.0 | 1058.0 | 4374.5 | nan | 7.31 | 34.5 | 65.0 | 37.0 | 3.0 | 1.0 | REJECTED | 4 maxDD +7.2pts |
| E1_k030_OOSC | E1 | k=0.30 (IS-best) | OOS_C | through_1bp | 2.0 | 10.0 | 1546.0 | 1239.9 | nan | 3.26 | 27.7 | 80.0 | 44.0 | 3.0 | 3.0 | REJECTED | 4 maxDD +8.1pts |
| H4_r2_Bopen | H4 | risk 2pct | B_open | through_1bp | 2.0 | 10.0 | 708.0 | 378.2 | nan | 2.07 | 27.0 | 38.0 | 22.0 | 4.0 | 1.0 | REJECTED | 1 |
| H4_r2_OOSC | H4 | risk 2pct | OOS_C | through_1bp | 2.0 | 10.0 | 949.0 | 411.2 | nan | 2.22 | 19.6 | 53.0 | 28.0 | 4.0 | 4.0 | REJECTED | 1 |
| H8_IS | H8 | expanded14 | IS | through_1bp | 2.0 | 10.0 | 500.0 | 121.9 | nan | 0.37 | 28.3 | 25.0 | 17.0 | 4.0 | 4.0 | REJECTED | 1 |
| H8_OOSC | H8 | expanded14 | OOS_C | through_1bp | 2.0 | 10.0 | 926.0 | 190.0 | nan | 0.63 | 28.3 | 46.0 | 26.0 | 5.0 | 5.0 | REJECTED | 1 |
| H8_Bopen | H8 | expanded14 | B_open | through_1bp | 2.0 | 10.0 | nan | nan | nan | nan | nan | nan | nan | 5.0 | 5.0 | CI JOB FAILED | runner failure; rejected already on IS+OOS_C |
| E2 | E2 | seam confirm | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | REJECTED | 5 |
| H2 | H2 | RS ordering | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | REJECTED | 5 |
| H3 | H3 | pyramiding | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | REJECTED | 5 |
| H5 | H5 | DD de-size | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | REJECTED | 5 |
| H6 | H6 | idle-cash breakout | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | REJECTED | 5 |
| H7 | H7 | BTC regime | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | REJECTED | 5 |
| H9 | H9 | bear RSI bounce | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | nan | REJECTED | 5 |
| H1S2_Bopen | H1 | seats=2 (IS-best corrected) | B_open | through_1bp | 2.0 | 10.0 | 852.0 | 121.4 | nan | 0.39 | 17.2 | 36.0 | 20.0 | 6.0 | 1.0 | REJECTED | 1,2 |
| H1S2_OOSC | H1 | seats=2 (IS-best corrected) | OOS_C | through_1bp | 2.0 | 10.0 | 1137.0 | 294.2 | nan | 3.19 | 10.0 | 72.0 | 36.0 | 6.0 | 6.0 | REJECTED | B_open failed (both required) |
| SEALED_final | FINAL | RB x2 v60-final | B_sealed | through_1bp | 2.0 | 10.0 | 249.0 | 96.88 | -3.12 | -0.12 | 26.0 | 12.0 | 8.0 | 6.0 | 6.0 | PASS sec9 | loss 3.1% <=40%, maxDD 26.0% <= 2x baseline; run ONCE, re-sealed |
| SEALED_final_pess | FINAL | RB x2 v60-final | B_sealed | through_tick | 5.0 | 10.0 | 303.0 | 91.46 | -8.54 | -0.37 | 23.2 | 14.0 | 7.0 | 6.0 | 6.0 | PASS sec9 | pessimistic twin of the single sealed run |

تفاصيل الرفض بالأرقام في graveyard.md. القاعدة: الكلّ على B_open وOOS_C معاً مقابل RB، وتحسّن <5% ضجيج.

## ٨) النهائي مقابل RB

| config | window | n | fill | slip | fee | final$ | CAGR% | Calmar | maxDD% | median_mo% | p10_mo% | R>=5 | R>=10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| RB | B_open | 708 | through_1bp | 2 | 10 | 422.09 | 61.61 | 2.25 | 27.34 | 0.55 | -6.91 | 38 | 22 |
| FINAL (rb) | B_open | 708 | through_1bp | 2 | 10 | 422.09 | 61.61 | 2.25 | 27.34 | 0.55 | -6.91 | 38 | 22 |
| RB | OOS_C | 949 | through_1bp | 2 | 10 | 468.66 | 48.35 | 2.46 | 19.62 | -0.11 | -5.05 | 53 | 28 |
| FINAL (rb) | OOS_C | 949 | through_1bp | 2 | 10 | 468.66 | 48.35 | 2.46 | 19.62 | -0.11 | -5.05 | 53 | 28 |

## ٩) الإجهاد + «ما انهار»

**ما انهار أولاً:**
- Drop-Top-10: B_open ‏$−100.38 وOOS_C ‏$−44.82 (من كتب RB) — الربح كله في أفضل 10 صفقات.
- التنفيذ المتشائم (through_tick+slip5): B_open ‏Calmar 0.50 وmaxDD ‏50.8% (n=685)؛ OOS_C ‏Calmar 0.17 وmaxDD ‏43.9% (n=946) — انهيار >50% في Calmar.
- تأخير الدخول شمعة واحدة: IS ‏final $125.7 (n=272) وB_open ‏$120.3 (n=296) — حافة الدخول هشّة زمنياً.
- LOCO: لا عملة واحدة تحمل النتيجة (B_open ‏$237–$470 عند حذف أي عملة).
- Bootstrap كتل 3 أشهر (5000): B_open وسيط final ‏$489.7 وp5 ‏$140.0؛ OOS_C وسيط $512.8 وp5 ‏$194.6 (diag/RB_*_bootstrap.csv).
- اختبارات السببية أُعيدت على النسخة النهائية (tests/test_causality*.py): انظر سجل الالتزام المرافق.
- مصفوفة fill×slip المخفّضة (أمر المالك D11): متفائل touch/slip0 — ‏IS ‏Calmar 6.21 (n=574)، OOS_C ‏4.84 (n=1080) — للعرض فقط، لا قرار عليه.

## ١٠) B_sealed 2022 (مرة واحدة، §9)

| config | window | n | fill | slip | fee | final$ | CAGR% | Calmar | maxDD% | median_mo% | p10_mo% | R>=5 | R>=10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| FINAL (rb) | B_sealed | 249 | through_1bp | 2 | 10 | 96.88 | -3.12 | -0.12 | 26.00 | -1.03 | -8.33 | 12 | 8 |

الحكم §9: الخسارة 3.1% وmaxDD 26.00% — يُقارن بحدّ خسارة 40% وmaxDD ضعف خط الأساس. أُعيد ختم النافذة؛ لا تغييرات بعدها.
| FINAL pess | B_sealed | 303 | through_tick | 5 | 10 | 91.46 | -8.54 | -0.37 | 23.25 | -4.11 | -10.69 | 14 | 7 |

## ١١) التقدير الواقعي (§10)

- الأشهر الكليّة: 95 | متوسط الشهر: +3.85% | CI95 للمتوسط (bootstrap 10000): [+1.43%, +6.57%]
- P(شهر ≥0%): 47.4% | P(شهر ≥20%): 9.5% | P(شهر ≥50%): 2.1%
- أسوأ شهر: -10.46% | أفضل شهر: +68.64% | أشهر حمراء: 50/95

| رأس مال | عند متوسط الشهر (مركّب شهرياً، 12 شهراً) | عند p10 للشهر |
|---|---|---|
| $100 | $157 | $43 |
| $1,000 | $1,574 | $433 |
| $10,000 | $15,744 | $4,331 |

تعويض الأشهر الحمراء: مجموع الأشهر الحمراء -219.6% عبر 50 شهراً؛ أكبر شهر أخضر واحد (+68.6%) يعوّض 15.6 شهراً أحمر متوسطاً (-4.39%).

## ١٢) حساسية النتائج

B_open: ‏touch/slip0 أعطى $161.75 (n=756، مجموع R ‏+140.5) بينما through_1bp/slip2 أعطى $422.09 (n=708، مجموع R ‏+228.7) — الأشدّ صرامةً ربح أكثر، عكس الحدس. التفكيك (diag/sensitivity_bopen.csv): الصفقات المشتركة 454 صفقة ساءت تحت through (‎+113.1R ← ‎+89.5R)، لكن 254 صفقة دخلها RB فقط جمعت +139.2R (متوسط +0.55، منها 17 عند R≥5) مقابل 302 صفقة touch-only جمعت +27.4R فقط. السبب: اعتماد على المسار — حشو أشدّ يغيّر أيّ الصفقات تحتلّ المقاعد والتبريدات، فيحرّر مقاعد لصفقات أفضل. **لم يُغيَّر أي شيء بسبب هذا القسم** (أمر المالك).

## ١٣) التجارب والتحذيرات وملفات الالتزام

- مجموع التجارب المسجلة: 39 صفاً في trials.csv (تشمل المسجلة قبل التنفيذ والمرفوضة).
- **تحذير تحيّز البقاء: كل عملات الاختبار نجت إلى 2026** — النتائج متفائلة بنيوياً؛ العملات الميتة (OOS_D) معلوماتية فقط.
- **OOS_A ملوثة** (2025-01→2026-11): معلوماتية فقط، لم تُستخدم في أي قرار.
- عدد مرات النظر إلى B_open حتى الآن: 6 (مفهرس في trials.csv).
- ملف واحد لإعادة الإنتاج: `python بوت الاستثمار/v60_lab/assemble_final.py` بعد جلب الخلايا من فرع results-v60؛ التشغيل الكامل للخلايا: workflow ‏run-v60-cell على فرع العمل مع بيانات data-v60.

FINAL = rb. End of report.