# graveyard — rejected hypotheses, numbered reasons

> **تحذير تحيّز البقاء: كل عملات الاختبار نجت إلى 2026**

Reason codes: 1 = Calmar not higher on B_open+OOS_C together · 2 = final_equity down ·
3 = golden-tail law broken (0.6) · 4 = maxDD up more than 3pts · 5 = not implementable
inside the frozen reference without surgery (DECISIONS D3) · 6 = median_monthly or
p10_monthly down · 7 = improvement < 5% on both decision windows (noise, 7.3) ·
8 = C1a plateau failed (sample-only).

| id | hypothesis | verdict | reason | evidence (window, n, fill, slip, fee) |
|---|---|---|---|---|
| C1A_t2.5_f0.5 | C1a chosen on IS (Calmar 5.53) | REJECTED | 1,2,3,8 | B_open n=770 through_1bp s2 f10: final 195.8 (RB 422.09), Calmar 0.73 (RB 2.25), R>=5 25 vs 38 (-34%, golden-tail law broken), maxDD 34.5%; OOS_C n=1024: Calmar 2.41 vs RB 2.46. IS plateau also failed: neighbours f0.4=4.65, f0.6=4.50 < 85% of best 5.53 (=4.70) |
| E1_k030 | E1 limit offset 0.30xstop (IS-chosen, IS Calmar 5.36) | REJECTED | 4 | B_open n=1058: Calmar 7.31, final 4374.5, R>=5 65 — but maxDD 34.5% vs RB 27.34% (+7.2pts > 3pt limit); OOS_C n=1546: Calmar 3.26, final 1239.9, maxDD 27.7% vs 19.62% (+8.1pts). §7 requires ALL criteria |
| H4_r2 | H4 risk sizing 2% (only binding value; 4%/6% no-ops on IS) | REJECTED | 1 | B_open n=708: Calmar 2.07 vs RB 2.25; OOS_C n=949: Calmar 2.22 vs RB 2.46 |
| H8_expanded14 | H8 universe_v1 expansion | REJECTED | 1 | IS n=500: Calmar 0.37 vs RB 2.88 (never advanced legitimately); OOS_C n=926: Calmar 0.63 vs 2.46, final 190.0 vs 468.66; B_open CI job failed (runner) — not needed, IS+OOS_C already reject |
| E2 | E2 seam-touch + 5m close confirm | REJECTED | 5 | not expressible without frozen-engine surgery (D3/D9) |
| H2 | H2 RS ordering at contention | REJECTED | 5 | ordering lives inside frozen engine seat allocation (D3) |
| H3 | H3 risk-free pyramiding | REJECTED | 5 | position-add logic absent from frozen engine (D3) |
| H5 | H5 DD de-sizing 0.6 at -10% | REJECTED | 5 | equity-feedback sizing absent from frozen engine (D3) |
| H6 | H6 idle-cash 4H breakout module | REJECTED | 5 | second strategy module outside frozen engine (D3) |
| H7 | H7 BTC EMA100 regime sizing | REJECTED | 5 | regime-conditional sizing absent from frozen engine (D3) |
| H9 | H9 bear RSI bounce module | REJECTED | 5 | second strategy module outside frozen engine (D3) |
| H1_seats2 | H1 seats=2 (IS-chosen after D13 correction: IS Calmar 3.94) | REJECTED | 1,2 | B_open n=852 through_1bp s2 f10: final 121.4 (RB 422.09), Calmar 0.39 (RB 2.25); OOS_C n=1137: Calmar 3.19 (RB 2.46) — §7 requires BOTH windows, B_open collapse rejects |
| M_Harvest_dual | 1H sweep+CISD harvester, TP1 +2R/50%, TP2 +3.5R, dual $300 with E1 seat | REJECTED (as built) | 1,2 | Harvest seat alone: IS n=1194 net -$144.88 on $150 seat (win 33.1%, avgR -0.123); B_open n=1406 net -$130.78 (36.1%, +0.008R); OOS_C n=2338 net -$149.86 (32.8%, -0.123R); dual profits are entirely the (already rejected) E1 seat. No retuning after seeing judgement windows; redesign = new pre-registered hypothesis. DUAL_FREQ_REPORT.md |
| V62_E1_k030_plateau | control + E1 k=0.30 as final combo, protected by pre-registered plateau shield (IS grid k={0.20,0.25,0.30,0.35,0.40}) | REJECTED — E1 buried DEFINITIVELY | plateau (a) | IS grid through_1bp s2 f10, CAGR Calmar: k0.20=4.97 (DD 26.18%), k0.25=2.45 (DD 33.53%), k0.30=5.36 (DD 27.67%, R>=10 26), k0.35=7.12 (DD 21.26%), k0.40=3.82 (DD 35.42%). Condition (a) needs Calmar(0.25)>=0.7xCalmar(0.30)=3.75: 2.45 FAILS (right side passes 7.12). Conditions (b) DD 27.67<=36% and (c) R>=10 26>=14 pass but ALL must hold together. k=0.30 is an isolated spike with a valley on its left, not a plateau. Judgement windows never looked under v62 (looks 0/0); B_sealed never opened; control (RB) remains the final combo and v60-final stays king. No post-hoc reinterpretation. results/v62/e1_k*__IS__through_1bp__s2.csv |
| V63_USD1 | flat $1 risk (dollarR pinned to $1, cap cash) | REJECTED (IS) | IS-gate | IS n=510 through_1bp s2 f10: final 225.94 vs control 244.94, Calmar 2.37 vs 2.88, DD 21.23%. On $100 the $1 law cannot bind (median stop 0.45% needs $222 notional > cash; median realized risk $0.449) — a capital-adequacy fact, not alpha. Judgement never looked. |
| V63_USD1FLOOR | USD1 + floor arm +3R/floor +1R | REJECTED (IS) | IS-gate | IS n=565: final 179.53, Calmar 1.68, sumR 94.4 vs 156.2, R>=10 11<14 |
| V63_KNIFEOFF | V50_KNIFE_X=-99 (knife scratch off) | REJECTED (IS) | IS-gate | IS n=523: final 243.35 vs 244.94, Calmar 2.81 vs 2.88, sumR 150.5 vs 156.2 — neutral; knife is neither protection nor bleed on IS |
| V63_FLOOR | control + arm +3R/floor +1R | REJECTED (IS) | IS-gate | IS n=565: final 180.60, Calmar 1.69, sumR 94.4, R>=10 11<14 — C1a-family floor rejected a third time (t2.5/f0.5, t3/f0.5 lineage, now t3/f1.0) |
| V63_DELAY | 1-bar delayed fill (next_bar) | REJECTED (IS) | IS-gate | IS n=272 (from 510): final 125.65, Calmar 0.62, R>=10 8 — the instant seam limit fill is the edge itself |
| V64_SR1 | sweep-reclaim 1H + displacement confirm (new edge) | REJECTED (IS screen) | new-edge screen | IS: final 99.89, Calmar -0.02, sumR 0.5/259 trades |
| V64_SR2 | sweep-reclaim 1H, no confirmation | REJECTED (IS screen) | new-edge screen | IS: final 100.95, Calmar 0.05, sumR 4.7/454 |
| V64_BR1 | 1H 20-bar breakout trend | REJECTED (IS screen) | new-edge screen | IS: final 96.22, Calmar -0.18, sumR -22.8/1102 |
| V64_XSM1 | cross-sectional momentum top-3 monthly | REJECTED (judgement) | 1 (DD law D16) | IS 372.25/2.51 screen-pass; B_open final 5527 Calmar 4.05 but maxDD 69.34%; OOS_C 155.13/0.17, DD 70.48% |
| V64_XSM2 | XSM1 + Faber 200d cash filter | REJECTED (judgement) | 1 (DD law D16) | IS 215.38/1.27, DD 36.96%; B_open DD 69.56%; OOS_C final 81.68 (losing), Calmar -0.07, DD 73.14% |
| V65_DM1 | dual momentum (absolute+relative, inv-vol, daily SMA exit) | REJECTED (IS screen) | new-edge screen | IS: final 177.30, Calmar 0.88, DD 37.89% — systemic DD immune to per-coin filters |
| V65_DM2 | DM1 + vol-target overlay | REJECTED (IS screen) | new-edge screen | IS: final 175.08, Calmar 0.92, DD 35.04% — vol-trimming taxes return as much as it cuts DD |
