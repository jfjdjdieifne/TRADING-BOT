# DECISIONS — conservative interpretations, one line each (question, choice, reason)

| # | question | choice | reason |
|---|---|---|---|
| D1 | Section 1.4 matrix (96 cells) vs decision-critical runs compete for the single heavy process | RB and decision-path runs first; matrix cells complete afterwards in the same checkpointed queue and are listed as un-run until their CSV exists | 0.8 allows one heavy process; no decision may rest on an un-run cell |
| D2 | C1a in 2.4b matrix variant "x2c1a" | the engine-native C1a already installed in engine_v60 (trigger 3.0, floor 0.50) | it is the registered C1a definition from the forensics |
| D3 | Hypotheses that need new engine subsystems (H2 ordering, H3 pyramiding, H5 DD-sizing, H6/H9 idle-cash modules, H7 regime sizing, E2 5m-confirm) if not expressible as engine globals or the engine_v60 source-transform wrapper | recorded in graveyard as rejected-reason-5 (not implementable inside the frozen reference without surgery), never approximated silently | 0.4 forbids unregistered changes; a silent approximation would be a different hypothesis |
| D4 | Section 3.7 D1 (cooldowns off) | run as a labelled diagnostic on RB windows only, never an acceptance candidate | the document itself labels it diagnostic-only |
| D5 | Seat occupancy (0.9) | sum(exit-entry durations of closed trades) / window duration | only closed-trade data exists for every book |
| D6 | B&H basket benchmark | equal-weight, monthly rebalanced, coins with data in that month, from 1h closes | matches 0.9 wording |
| D7 | OOS_C for base-8 in this document | the registered OOS_C window run on the base 8 (book exists from the oracle task); universe-expansion OOS_C is H8's separate run | the base-8 OOS_C books were already produced under RB for the oracle task |
| D8 | Section 3.4 "did a full ICT signal appear" | observable from the trade book only as an actual bot entry on that coin in that month; marked ict_signal_completed_from_book | no engine-internal setup log exists in any preserved book; inventing one would be a synthetic reconstruction |
| D9 | H1 seat priority "lowest stop% first" | seats implemented via SLOTS + MAX_OPEN_POSITIONS; competition order stays the engine's native SMT order | stop%-priority ordering is not expressible without surgery to the frozen reference |
| D10 | Stage-1 queue duration (26 engine cells at ~30-50 min each) exceeds one session | the checkpointed driver_stage1.py keeps running as a single background process; every finished cell is committed; un-run cells are never used in any decision | 0.8 checkpoint/resume law; processes persist across sessions in this environment |
| D11 | Owner speed order: matrix 1.4 reduced | only RB (done), pessimistic through_tick+slip5, optimistic touch+slip0 on IS/B_open/OOS_C enter the report matrix; remaining 1.4 cells stay at the back of the queue | owner order this turn, no decision rule changed |
| D12 | Owner speed order: cells on GitHub Actions | one cell per matrix job (max-parallel 10), data = repo legacy + data-v60 parquet, results pushed to results-v60 branch only | owner order this turn |
| D13 | H1 seats first run was byte-identical to RB | FULL_100_DEPLOY top-up neutralises SLOTS; H1 re-tested on IS with FULL_100_DEPLOY=false so each seat is sized cash/SLOTS | implementation correction inside the registered H1 definition, still IS-only at this point |
| D14 | H4 dollarR at 4%/6% is a no-op (cap = cash for typical stop%) | chosen value = 2% (only value that binds at all, highest IS Calmar) | 7.1 choose on IS only |
