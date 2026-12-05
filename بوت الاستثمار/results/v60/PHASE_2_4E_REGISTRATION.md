# PHASE 2.4e — execution hypotheses E1/E2, REGISTERED before any execution

> **تحذير تحيّز البقاء: كل عملات الاختبار نجت إلى 2026**

Registration commit precedes any E run. Both are config options, default OFF.
Evaluation law (owner): through_1bp, slippage=2 only. Discovery on IS,
decision on B_open + OOS_C together. Accept E only if, on B_open AND OOS_C:
Calmar > realistic baseline (x2, through_1bp, slippage=2, fee=10),
final_equity not down, n(R>=5) not down more than 10% vs realistic baseline.
Every trial is logged in trials.csv.

| id | rule (exact) | values | stop | R basis |
|---|---|---|---|---|
| E1 | resting limit moved UP by k × stop_dist above the Seam: limit = seam + k×(seam − stop); fill at that limit (or bar open if it gaps below it) | k ∈ {0.10, 0.20, 0.30} | absolute stop price unchanged | R computed from the ACTUAL fill price |
| E2 | confirmatory entry: price touches the Seam, then a 5m candle CLOSES above the Seam → market entry at the NEXT 5m bar open, with real slippage + fee | single value, no parameters | absolute stop price unchanged | R computed from the ACTUAL fill price |

Status at registration: NOT implemented, NOT run. Implementation happens only after the 2.4b interim report, per owner order.
