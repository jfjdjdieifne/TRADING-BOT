# Independent ICT Chart Review — Short Window 2023-03/04

## Purpose and method

> **Interpretation status:** The visual descriptions in this document are provisional. They were drafted from the earlier chart pack before the entry-time candle leakage was discovered. The corrected strict-cutoff chart pack is now available, but every visual judgement below must be re-read against those corrected images before it is promoted to a verified independent label. The raw trade outcomes and copied engine fields are separate data records; they do not validate the prose chart interpretations.


This review treats the strategy's ICT labels as hypotheses, not ground truth. The visual read was made from Binance Spot OHLCV charts (4H, 1H, 15m, 5m) generated without strategy annotations. Entry and initial stop are shown; post-entry outcome charts and engine labels are kept separate.

The 12-case blind-validation batch was sampled in a stratified way (4 WIN, 4 LOSS, 4 BE in the underlying selection). B01 and B05 repeat two cases from the earlier pilot, so they are excluded from the strictly unseen subset. Ten cases remain unseen in the blind pass: B02-B04 and B06-B12. A thirteenth case (the remaining SWIN) was added, completing chart coverage of every positive trade in the short window (4 WIN in the pilot, 2 additional WIN, 1 SWIN).

Source run for the original trade records:
https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48572776542

Corrected strict-cutoff chart pack (13 cases, raw OHLCV, candle-only pre-entry charts, and separate outcome charts):
https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48579963463
Artifact ID: 16422330275 (SHA256: d9b0f84a9126664d41cce9d819dbb6a6def3d6605905a7ef215fc73458c0d86a)

## Provisional visual notes — pending re-review on strict-cutoff charts

These are qualitative chart reads, not automated signal rules.

| Case | Independent read at decision time | Initial assessment |
|---|---|---|
| B01 ETH | 4H broad range; 1H had rallied from a prior low but was now falling sharply; 15m/5m showed a strong sell impulse into the entry area with only a small base/rebound. | Ambiguous; no clear execution-TF confirmation visible. |
| B02 BTC | 4H structure broadly bullish, but 1H/15m/5m were in a pullback/down leg. The local low had only a modest rebound; no convincing execution-TF structure reclaim at entry. | Wait for local bullish shift; otherwise NO TRADE. |
| B03 BNB | 1H had a conspicuous lower-wick flush and recovery, but by entry price was ranging; 15m/5m did not show a decisive break out of the local range. | Possible earlier reversal, but entry confirmation unclear. |
| B04 AVAX | 4H, 1H, 15m and 5m all showed persistent downside delivery; entry was during a weak pause near lows, without a clear reclaim. | NO TRADE. |
| B05 SOL | 4H remained broadly weak, but 1H had made a major recovery from the 16 area toward 20; entry followed a retracement of that impulse. 15m/5m were weakening, so the pullback needed a local shift. | Potential pullback continuation; confirmation quality is borderline. |
| B06 ETH | 4H and 1H were strongly bearish; 15m was basing and 5m had a small rebound, but no meaningful higher-timeframe reversal. | NO TRADE pending structural change. |
| B07 LINK | Downtrend visible on all four frames; repeated lower highs/lows and no credible bullish displacement before entry. | NO TRADE. |
| B08 ADA | 4H remained weak, while 1H had rallied strongly from the 0.30 area to 0.36; by entry, 15m/5m had retraced and flattened near 0.34 without a fresh local reclaim. | Potential higher-TF reversal pullback, but execution confirmation absent. |
| B09 AVAX | 4H had made a major reversal from roughly 14 toward 17.8; entry was during a retracement/consolidation around 15.5. 1H/15m were still correcting, so the quality of the pullback mattered. | Potential continuation of the larger reversal. |
| B10 ETH | 4H remained weak, but 1H/15m showed a violent sell-side flush from the 1950 area toward 1800 followed by a strong reclaim toward 1875; entry came on a retracement after that response. | Strongest reversal narrative in this batch. |
| B11 BNB | 4H was mixed after a large rally and decline; 1H/15m/5m were fading, with no fresh bullish shift at entry. | NO TRADE. |
| B12 AVAX | After the 4H peak, price was delivering lower on 1H/15m/5m; entry was into continuing downside pressure near 18.2 without a visible bullish reclaim. | NO TRADE; apparent low-taking alone is insufficient. |
| B13 XRP | 4H was broad range; 1H/15m/5m showed a sharp sell-side flush toward 0.47 followed by a clear reclaim toward 0.50, then a controlled sideways retracement around entry. | Credible short-term reversal response; 4H remains range context. |

## Outcome reveal after the visual pass

| Case | Engine result | Net PnL | MFE (R) |
|---|---:|---:|---:|
| B01 | WIN | +12.4847 | 30.22 |
| B02 | LOSS | -0.9130 | 4.93 |
| B03 | BE | -0.00046 | 1.57 |
| B04 | LOSS | -0.8985 | 1.00 |
| B05 | WIN | +10.4112 | 10.82 |
| B06 | BE | -0.00044 | 1.66 |
| B07 | BE | -0.00040 | 3.40 |
| B08 | LOSS | -0.9415 | 1.67 |
| B09 | WIN | +27.2312 | 18.40 |
| B10 | WIN | +4.8236 | 10.01 |
| B11 | BE | -0.00044 | 3.67 |
| B12 | LOSS | -0.8150 | 7.00 |
| B13 | SWIN | +0.6015 | 1.80 |

MFE is a post-entry outcome statistic, not information available at entry. Very large R values must also be interpreted against the small initial stop distance; they are not equivalent to similarly large percentage price moves.


## Provisional pilot visual notes — pending re-review on strict-cutoff charts

The first nine-case pilot was used to validate the chart renderer and establish the review protocol. Its four positive cases overlap two cases in the blind batch, so they are not counted as fresh blind observations.

| Case | Independent pre-entry read | Outcome |
|---|---|---|
| C01 AVAX | 4H/1H were still bearish, but 15m/5m had made a sharp low near 15.8 and recovered toward 16.1; entry was on a pullback around 15.97. This is a countertrend reversal hypothesis, not a trend-following long. | WIN, +$4.67, MFE 12.67R |
| C02 SOL | 4H remained weak, but 1H had built a meaningful recovery from near 16 toward 20; entry followed a pullback near 19.1. | WIN, +$10.41, MFE 10.82R |
| C03 ETH | 4H was ranging; 1H had recovered from a prior low, but the immediate 15m/5m view showed a hard sell impulse into the entry area. The entry looked early without a clear local reclaim. | WIN, +$12.48, MFE 30.22R |
| C04 ADA | 4H was constructive after a rally from about 0.34 to 0.41, while 1H/15m/5m were pulling back into the 0.389 area. The long depended on the larger bullish context holding. | WIN, +$5.78, MFE 7.94R |
| C05 ADA | Clear bearish delivery across 4H/1H/15m; 5m was drifting lower with no convincing reclaim. | LOSS, -$1.30, MFE 0.31R |
| C06 SOL | 4H/1H/15m bearish; a 5m bounce from a local low was not enough to prove a market-structure shift. | LOSS, -$2.10, MFE 0.06R |
| C07 BNB | Persistent lower highs/lows on the higher and execution frames; no fresh bullish response at entry. | LOSS, -$0.69, MFE 0.50R |
| C08 XRP | 4H range and 1H prior recovery, but the immediate 15m/5m selloff had only partially bounced. | LOSS, -$1.27, MFE 0.72R |
| C09 ETH | 4H range and 1H recovery; 15m/5m sold sharply into 1785 then bounced toward 1797 before entry near 1790. A plausible reversal attempt, but not a confirmed trend change. | BE, approximately flat after fees, MFE 2.98R |


## What the engine claimed for the same cases

Fields below are copied from the engine trade records only for comparison; they are not accepted as independently verified facts.

| Case | 1H flow | 4H flow | Engine 1H low-raid | Unicorn 1H/4H | Post-entry disp BOS/MID |
|---|---|---|---:|---|---|
| B01 | BEAR | BEAR | yes | no / yes | yes / yes |
| B02 | BEAR | BULL | yes | yes / yes | yes / yes |
| B03 | BULL | BULL | yes | yes / yes | no / yes |
| B04 | BEAR | BEAR | yes | no / no | yes / yes |
| B05 | BEAR | BULL | yes | no / no | yes / yes |
| B06 | BULL | BEAR | no | yes / no | no / no |
| B07 | BEAR | BEAR | yes | yes / no | yes / no |
| B08 | BEAR | BULL | yes | yes / yes | no / no |
| B09 | BULL | BEAR | no | no / yes | yes / yes |
| B10 | BEAR | BEAR | yes | no / no | yes / yes |
| B11 | BEAR | BEAR | yes | yes / no | yes / no |
| B12 | BEAR | BEAR | yes | yes / yes | yes / no |
| B13 | BULL | BEAR | no | yes / yes | no / no |

All 13 records have confirm_idx = -1 and confirm_kind = "?" in the sampled export. This is an engine-export field, not proof that a human-readable confirmation concept never occurred. The engine's disp_bos and disp_mid fields are post-entry observations, not proof that confirmation existed at entry.

## Preliminary findings

1. **The engine's 1H low-raid label is not discriminative in this sample.** It is true in 10/13 cases, including all four losses. A sweep label by itself does not establish reversal intent.
2. **Unicorn is also not a sufficient explanation.** It appears in winners, losses and BE trades. Its presence does not establish that the market changed direction.
3. **The most useful visual distinction is the market's response after a liquidity event, not the event label alone.** The stronger positive cases show a substantial repricing/recovery away from a low followed by a retracement; several losses show continued downside delivery or a stale prior raid without a fresh local reclaim.
4. **A higher-timeframe bullish label does not rescue a poor entry.** B02 and B08 had 4H flow labelled BULL but the execution frames were still falling or had not confirmed a fresh turn.
5. **A lower-timeframe entry can be early even when the larger reversal is real.** B05/B09 show a larger recovery already underway, but the entry still needs a defensible retracement and invalidation point.
6. **Trade management is a separate failure class.** B07 and B11 reached 3.40R and 3.67R MFE but ended BE; B02 and B12 reached 4.93R and 7.00R MFE yet ended losses. These cannot be diagnosed as simple market-read failures without replaying the exact stop/exit sequence.

## What is not yet proven

- The visual review has not yet established exact swing-reference validity for every alleged sweep or BOS. That requires a candle-by-candle replay and explicit reference-level ledger.
- This is a small short-window sample, not a profitability certification.
- No entry parameters were changed and no optimization was performed.

## Next forensic step

For each sampled trade, independently reconstruct the last meaningful external and internal swing levels from raw OHLCV, then timestamp:
- when a candidate liquidity pool became objectively identifiable;
- whether price actually traded through it;
- whether the reclaim was a close or only a wick;
- whether a meaningful opposing swing was broken after the raid;
- whether the displacement occurred before or after the engine's fill;
- whether the return to the entry zone was a controlled mitigation or simply continued downside delivery.

Only after that ledger is complete should the engine's own Sweep/BOS/FVG/Unicorn timestamps be compared with the independent ones.


## Audit correction — strict pre-entry cutoff

The first chart-pack generator included the 5m candle whose timestamp equalled the engine entry timestamp in its so-called pre-entry image. Because the engine timestamp-to-candle execution convention had not yet been proven, that candle could contain information unavailable at the actual fill. The earlier chart images are therefore superseded and must not be treated as a valid blinded entry-time view. The corrected chart-only run completed successfully (Run 48579963463).

The generator was corrected to exclude every source 5m candle that was not fully closed by the entry timestamp, and to exclude any resampled 4H/1H/15m/5m candle whose full interval was not complete by that cutoff. The manifest records the exclusive cutoff and explicitly states that the entry-timestamp candle is not included. The corrected workflow rerun is the only chart pack to use for a decision-time visual audit.

Source-level implementation findings are documented separately in `docs/HALAL_SPOT_ENGINE_SEMANTICS_AUDIT.md`. In particular, the current code marks a swing as structural on FVG creation, and its BOS qualification can accept a pre-existing FVG; these semantics must be resolved by independent OHLC replay before any engine tuning.


## Strict-cutoff visual re-review — completed manually

All 13 corrected `blind_pre/*_blind.png` charts in artifact 16422330275 were inspected individually at 4H, 1H, 15m and 5m. The notes below supersede the earlier provisional visual descriptions above. These are chart-context judgements only; they do **not** certify a specific ICT sweep, MSS, FVG, OB or Unicorn event. Those labels require the independent timestamped event ledger and exact reference levels.

| Case | Strict-cutoff chart read | Entry-time interpretation |
|---|---|---|
| B01 ETH | 4H is a broad recovery/range, but 1H has just sold off sharply from the 1830 area toward 1780. 15m and 5m show a strong sell leg into the decision area with only a weak pause/rebound. | No demonstrated execution-TF bullish shift at the cutoff. The later WIN does not make this a valid decision-time confirmation. |
| B02 BTC | 4H remains broadly constructive after a multi-week advance. 1H is pulling back from the 28.8–29k region; 15m and 5m show persistent lower delivery into the 27.8k area. | Higher-TF context is not enough; no clear local bullish reclaim before entry. |
| B03 BNB | 4H is range-bound after a sharp repricing down. 1H contains an earlier deep lower-wick flush and recovery, but that response occurred well before entry; near the cutoff price is rotating around 313–315. 15m/5m are choppy, with no clean fresh expansion through a meaningful local high. | Earlier reversal response is visible, but the entry is late/unclear and lacks a fresh execution trigger. |
| B04 AVAX | 4H is in a persistent decline from above 21 toward 16. 1H, 15m and 5m all show lower highs/lower lows or continued downside drift into the cutoff. | No bullish structure change; NO TRADE on the visible evidence. |
| B05 SOL | 4H remains in a larger decline, but 1H has recovered strongly from the 16 area toward 20 and is retracing. 15m/5m are already fading from the rebound and have not shown a convincing fresh bullish break at the cutoff. | Plausible higher-TF reversal/pullback thesis, but entry timing is weak; a fresh local reclaim was still needed. |
| B06 ETH | 4H and 1H are bearish, with successive lower repricing from the 2100 region toward 1820. 15m/5m show a small base/bounce near lows, not a confirmed change in delivery. | Countertrend bounce only; no confirmed bullish structure. |
| B07 LINK | Downside structure dominates 4H, 1H, 15m and 5m. The 5m chart has a small reaction near the lows, but it does not reclaim a meaningful prior high. | NO TRADE; a low raid or small bounce alone is insufficient. |
| B08 ADA | 4H has recovered from roughly 0.30 toward 0.365 and is retracing. 1H had a strong bullish repricing leg, then a pullback. 15m/5m show a substantial decline followed by a compact base and mild recovery around 0.343. | Better higher-TF context than the losing downtrend cases, but the execution signal is still only a base/reaction, not a clearly proven bullish MSS. |
| B09 AVAX | 4H shows a major recovery from about 14 toward 17.8 followed by a pullback. 1H is also correcting; 15m is mostly sideways near 15.5 and 5m rolls over into the cutoff. | A valid larger reversal thesis is possible, but the entry is made during local weakness, not after a fresh confirmed execution shift. |
| B10 ETH | 4H is still below its prior high and has been weak. 1H/15m show a violent sell-side repricing toward 1800 followed by a strong rebound toward 1860; 5m shows the flush and recovery, then consolidation. | The clearest short-term reversal-response narrative in this set, but it remains counter to weak 4H context; exact sweep/reclaim/MSS sequence must be verified from the event ledger. |
| B11 BNB | 4H is mixed/ranging after a major rally and retracement. 1H shows an earlier abrupt breakdown and recovery, but 15m/5m are fading again toward the 312 area near entry. | No fresh bullish shift at the cutoff; the older recovery is not sufficient evidence for a new long. |
| B12 AVAX | 4H has rolled over from above 21; 1H shows a strong breakdown and continued lower highs. 15m/5m show the breakdown followed by low-level sideways consolidation, not a bullish reclaim. | NO TRADE; consolidation at lows is not itself reversal confirmation. |
| B13 XRP | 4H is a broad range. 1H/15m/5m show a sharp selloff toward 0.47 followed by a recovery toward 0.50 and sideways stabilization. | Credible short-term response from the lows; still need to prove which liquidity level was taken and whether the post-raid close actually broke a confirmed opposing swing before entry. |

### Raw-data integrity finding from the first replay

The first replay (Run 48581603397; artifact 16422397554) completed, but its event-count output is **superseded** by a methodological correction described below. It exposed a shared 80-minute 5m data gap in the 18-day lookback windows for B01 ETH, B02 BTC, B03 BNB and B11 BNB: 16 missing timestamps from 2023-03-24 12:40 through 13:55 UTC. The other nine cases had no missing 5m timestamps in their respective windows. The incomplete higher-timeframe bars are excluded rather than forward-filled. This gap predates all four affected entries, but it can alter swing and range context and must remain visible in any case-level verdict.

The first event ledger emitted over one million sweep rows because it counted repeated crossings of the same pivot level as separate sweep/reclaim observations. Those counts are not accepted as independent market events and must not be used for conclusions.

### Method correction and rerun

The independent replay was corrected on the working branch to:
- record the first liquidity-level breach separately from the first subsequent close back through the level;
- preserve unreclaimed breaches as such instead of silently discarding them;
- timestamp the reclaim and measure sweep-to-reclaim bars separately;
- search for a candidate opposing-swing close break only after the reclaim;
- retain only the first touch/reclaim episode for each confirmed pivot in this pass, avoiding repeated counting of one level as many events.

Updated source: `بوت الاستثمار/tools/reconstruct_independent_ict_events.py`  
Rerun workflow: https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48583703412  
The corrected run is pending at the time of this report update. No results from the corrected run are claimed here.


## First engine-vs-independent event comparison

The corrected replay completed successfully on commit `e0fdbfa565b8cfafb36031196a52483f1cd13e54` (Run 48583266532; artifact 16422497559; SHA256 `a3999e65b5784cab686fa4ba58e37f11ef96e29dbb699bc8b9fd60382b8a761c`). It produced 109,350 structure-ledger rows, down from 1,027,480 in the superseded pass. The first-touch event counts are still candidate observations, not a count of tradable setups: each pivot span is intentionally kept as a sensitivity variant, and every candidate requires later semantic review.

The table compares the engine's entry-time `nar_raid_low_1h` boolean with the latest independent 1H sell-side level breach in the pre-entry window. It also records whether the latest independent 5m sell-side event had a post-reclaim candidate close-break of the latest previously confirmed opposing swing before entry. This is a diagnostic comparison, not a claim that the candidate break is a fully validated ICT MSS.

| Case | Engine 1H low-raid | Latest independent 1H SSL event before entry | Latest 1H reclaim? | 5m post-reclaim candidate opposing close-break before entry? |
|---|---:|---|---:|---:|
| B01 | yes | 21:00, 1788.64 | no | no |
| B02 | yes | 17:00, 28090.06 | yes | no |
| B03 | yes | Apr 5 15:00, 313.90 | yes, Apr 5 22:00 | no |
| B04 | yes | 11:00, 16.28 | no | no |
| B05 | yes | 13:00, 18.90 | yes | yes, 13:20 |
| B06 | no | 09:00, 1806.00 | yes | no |
| B07 | yes | 23:00, 6.563 | yes, 00:00 | no |
| B08 | yes | Mar 14 22:00, 0.3374 | yes | yes, 01:25 |
| B09 | no | 02:00, 15.33 | yes | no |
| B10 | yes | 21:00, 1801.66 | yes | no |
| B11 | yes | 01:00, 311.70 | yes | no |
| B12 | yes | Apr 20 17:00, 18.55 | no | no |
| B13 | no | 09:00, 0.5158 | no | no |

Times are UTC; each timestamp is on the case's entry date unless a prior date is explicitly shown. The independent event is the last timestamped SSL breach for the chosen pivot sensitivity ledger in that timeframe; its reference level is included to make the comparison auditable.

### What this comparison establishes — and what it does not

- The engine's 1H low-raid flag is present in 10/13 cases, but its meaning is not equivalent to a fresh, reclaimed, execution-ready sell-side raid. B01 and B04 show the latest 1H SSL breach still unreclaimed at the cutoff; B12 is also unreclaimed. Several other cases have a reclaimed level but no subsequent candidate opposing-swing close-break on 1H.
- The flag is not a standalone confirmation: it is also present in the four engine LOSS/BE cases B02, B04, B08 and B12. Conversely, B06 and B09 have no engine low-raid flag while the independent ledger records earlier SSL breaches/reclaims.
- The 5m candidate close-break appears before entry in B05 and B08, despite different outcomes (WIN and LOSS). Thus even a plausible lower-timeframe shift is not sufficient by itself; location, higher-timeframe context, quality of the broken swing, stop placement and follow-through still matter.
- B13 is particularly instructive: the 15m/5m ledger detects a late SSL breach and same-bar reclaim around 17:15, but no candidate close-break through the selected opposing swing before the 17:30 entry. The visual recovery is real as a price response, but the stronger claim “confirmed 1H/15m MSS” is not supported by this pass.
- The event engine deliberately uses a simple latest-confirmed wick-pivot reference. It does not yet classify external versus internal liquidity, equal-high/low pools, dealing-range relevance, displacement quality, or a coherent multi-timeframe protected swing. The word “candidate” is therefore essential.

Corrected event ledger artifact: https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48583266532  
Corrected source: `بوت الاستثمار/tools/reconstruct_independent_ict_events.py`

The next validation layer must retain the exact reference pivot ID/time, test alternative pivot sensitivity without selecting the best-performing variant, and distinguish a first breach, reclaim, close-break, and subsequent displacement/mitigation as separate causal events. Only then should these records be reconciled with the engine's raw box/sweep/BOS/FVG/Unicorn timestamps.


### Important semantic distinction: engine raid flag is not a classic swing-low SSL label

A source re-read of `ChartCanvas._read_narrative`, `raid_low_reclaimed` and `raid_high_failed` (in `strategy_v36_ict_champion.py`, around lines 1586–1648) shows that the engine's raid booleans are based on **active internal box boundaries**, not on independently confirmed wick-fractal swing highs/lows:

- Engine low-raid event: while a Blue box remains ACTIVE, the bar's low trades below `b.y_bottom` and that same bar closes back above `b.y_bottom`.
- Engine high-raid event: while a Red box remains ACTIVE, the bar's high trades above `r.y_top` and that same bar closes back below `r.y_top`.
- The narrative flag then checks only whether the latest raid index is later than the latest Red-box break / Blue-box breakdown index. It does not expire the raid by elapsed bars or require a new independent swing structure to validate it.

Therefore the comparison table above is intentionally **not** a direct parity test of two identical definitions. It tests whether the engine's box-boundary raid state coincides with a separate raw-wick swing-liquidity sequence. A mismatch may reflect different reference objects, stale state, or event timing—not automatically a coding error. The next audit must export the engine's exact box UID, boundary price, creation time, raid time, and invalidation/break time, then compare those with the independent pivot IDs and timestamps.


### Pivot-lineage ledger revision

A subsequent successful run added stable `pivot_id` values to every pivot and sweep row, plus the exact opposing-pivot occurrence time, confirmation/known time, and pivot kind used by each candidate close-break. This removes ambiguity when multiple sensitivity spans identify nearby levels.

- Run: https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48584854695
- Artifact ID: `16423138455`
- Artifact SHA256: `35b8a68b9de455a41b3d14ca0b1adbff78009b0f86e8943e1bef2b08447007eb`
- Structure ledger: 109,350 rows; 30 columns, including stable pivot lineage and opposing reference lineage.
- FVG ledger: 18,642 rows.
- The separate unit-test workflow revision is now wired into the replay workflow; its run is tracked at https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48585179961. Do not treat the unit tests as passed until that run completes successfully.
- Read-only engine event-tape run: https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48584840284. It has compiled successfully and is still running the strict 60-day-warmup replay. A second run with the added structural-flag transition capture is queued at https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48585311395.

The first lineage artifact is valid for the stated candidate methodology, but the next promotion gate is successful automated tests plus the engine's exact box UID/event tape. The strategy file remains unchanged.


### Automated causal replay tests — passed

The replay workflow now runs four unit tests before the full OHLC replay. Run `48585179961` completed successfully, including compilation, all four tests, the 13-case replay, and artifact upload.

- Run: https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48585179961
- Artifact ID: `16423203979`
- SHA256: `d4622e932dc15bf4bdb2f983ab3130e1060aad805a8fb914ed04b5a5211547e0`
- The artifact includes stable pivot IDs and opposing-swing lineage, with the same 109,350 structure rows and 18,642 FVG rows.

The tests cover: delayed pivot knowability, exclusion of incomplete higher-timeframe bins, separate sweep/reclaim timestamps, and strict pre-entry cutoff. This validates those code invariants; it does not validate every candidate ICT interpretation or certify profitability.


### Engine event-tape instrumentation correction

The first engine event-tape run (48584840284; artifact 16423988137) completed, but review of the artifact showed it did not yet carry the symbol identity on every box-state event, and its raid-to-box association could duplicate matches when multiple active boxes were hit on one candle. It is therefore **not accepted for case-level reconciliation**.

The instrumentation was corrected to attach the symbol to each narrative canvas, capture structural-flag transitions, and pair each engine raid record one-to-one with the exact triggering active box UID (with an assertion that the counts match). The corrected run is queued at https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48585311395 and will be the first engine tape eligible for case-level joining if it completes successfully. No strategy code or trading rules were changed.


## Engine event tape — first successful exact box-identity capture

The read-only engine instrumentation completed successfully on Run 48585958378, using the unchanged strategy file and strict data pipeline.

- Run: https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48585958378
- Artifact ID: `16425730593`
- Artifact SHA256: `a44b08fb9f111da12a2beae859493f2648d7e904029f1535bbc88ad05a9eb527`
- 103,345 event rows and 28,760 completed-bar state snapshots across eight symbols and the 1H/4H narrative canvases.

### Findings from the actual engine internals

1. **Structural promotion is not a BOS event.** The tape contains 2,274 `BOX_SEMANTIC_CHANGE` events, all on BLUE boxes. Each is a transition from `structural=False` at box creation to `structural=True` later. Median delay from box creation to promotion is one timeframe bar (1 hour for 1H boxes; one 4-hour bar for 4H boxes). This is consistent with the source path that promotes a Blue box when the associated bullish FVG/green-zone geometry is drawn; the promotion itself does not prove a Red-box resistance break. The earlier source-code semantic finding is therefore observable in the running engine, not merely a dead-code concern.

2. **A single box can generate many raid records.** In the tape, 1H has 26,585 raid rows across 12,708 unique (symbol, box UID, direction) combinations; 6,581 combinations repeat, accounting for 20,458 rows, with one box/direction repeated up to 20 times. 4H has 7,233 raid rows across 3,407 combinations; 1,791 repeat, accounting for 5,617 rows, with a maximum of 13. These are repeated interactions with the same box boundary, not necessarily distinct liquidity pools or independent raids. The boolean narrative state is therefore a persistent latest-event state, not a count of fresh, independently validated swing-liquidity events.

3. **The tape preserves exact box identity and geometry.** Every raid row is linked to the active box UID, its creation time, top/bottom and the bar's sweep extreme/reclaim close. This allows us to distinguish repeated taps of one internal box from a new box or a new raw swing pivot.

### Critical matching caveat and next correction

The per-bar state tape is not itself the trade's setup-time snapshot. The engine records `setup_narrative = self._narrative(entry, stop, risk)` when a setup is drawn, before the resting order necessarily fills. A later fill can therefore occur after the narrative canvas has changed. Joining a generic per-bar snapshot to the fill timestamp can produce apparent mismatches and is not an acceptable exact parity test.

A follow-up instrumentation patch now hooks the engine's actual `ICTBoxEngine._narrative` call and writes the exact returned narrative fields, the engine's setup timestamp, execution timeframe, entry/stop geometry, and latest 1H/4H raid/break state to `engine_setup_contexts.csv`. This is still read-only and does not change the strategy. Run: https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48595723217. It must complete and its rows must be joined to the actual fills by symbol, execution timeframe and setup/entry lineage before any case-level mismatch is declared.

The original strategy and V60 remain unchanged. The current evidence supports a semantic audit of the engine's internal state; it does not yet justify a profitability claim or a strategy-rule change.


## Independent FVG geometry parity — exact match in the sampled windows

The engine's 1H/4H FVG boxes were compared against the independent three-candle wick-gap reconstruction using exact formation timestamp, lower boundary and upper boundary. The independent event ledger includes pivot-sensitivity copies, so those were deduplicated before comparison.

| Direction / frame | Engine unique boxes in replay | Independent unique FVGs in 13 case windows | Exact matches |
|---|---:|---:|---:|
| Bullish 1H | 2,168 | 417 | 417 / 417 |
| Bullish 4H | 576 | 104 | 104 / 104 |
| Bearish 1H | 1,854 | 411 | 411 / 411 |
| Bearish 4H | 442 | 108 | 108 / 108 |
| **Total** | **5,040** | **1,040** | **1,040 / 1,040** |

Every independent FVG occurrence in the 13 strict-cutoff case windows has an exact matching engine box at the same timestamp and with the same price boundaries. There were zero independent-only unmatched gaps. The extra engine boxes are from the wider replay interval outside the union of those 13 short case windows; they are not counted as mismatches.

**Interpretation:** the engine's basic 3-candle FVG geometry is independently corroborated in this sample. This does not validate the higher-level claim that every FVG is displacement, that the FVG caused a BOS, or that a nearby green box is a valid order block. Geometry and institutional meaning are separate claims. The observed FVG parity is a positive finding and narrows the audit: the priority defects are causal linkage, structural qualification, freshness and narrative semantics—not the basic gap calculation.

Independent source: `بوت الاستثمار/tools/reconstruct_independent_ict_events.py`  
Engine event artifact: Run 48585958378, artifact `16425730593`.

### Setup-time instrumentation status

The first attempt to export the exact setup-time narrative contexts completed, but its timestamp field was incorrectly sourced and the follow-up run failed because an unnecessary engine method hook was assumed. Those outputs are not used. The timestamp source has now been corrected to read the execution canvas's actual last processed close time, and the instrumentation no longer assumes that the engine exposes an `on_bar` method. Corrected run: https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48596553743. Only its artifact, after successful completion and timestamp/field validation, may be used for exact setup-to-fill matching.


### Green-zone / OB-candidate coupling observed in the live tape

The engine created exactly one `BULL_OB_CANDIDATE` green box at the same symbol, timeframe and creation timestamp as every bullish FVG box in this replay:

- 1H: 2,168 bullish FVG boxes and 2,168 green OB-candidate boxes; 2,168/2,168 share the same creation stamp.
- 4H: 576 bullish FVG boxes and 576 green OB-candidate boxes; 576/576 share the same creation stamp.

The price boundaries are not identical (the green box is the opposing-candle origin zone), but the one-to-one creation coupling is exact. This confirms the green zone is generated as part of the same FVG-creation event, not as an independently validated OB after a separately proven structural break. It may be a useful *candidate origin candle*; its name must not be treated as proof of a textbook ICT Order Block. Validation still requires showing that this candle is the last opposing candle of the specific displacement leg that caused a confirmed structure break, with correct event order and no intervening invalidation.


## Exact setup-time join: all 13 blind trades linked to the engine's real narrative call

The setup-context instrumentation now captures the actual `ICTBoxEngine._narrative(entry, stop, risk)` call made when a setup is drawn, rather than approximating it with the last generic per-bar snapshot. Run 48596553743 completed successfully.

- Run: https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48596553743
- Artifact ID: `16429727874`
- Artifact SHA256: `2fe652f0329fcf406704e0af34a60906d7090ef2ab1104182522ea189923745d`
- 1,323 setup-time narrative snapshots captured.

The 13 blind trade records were joined to these contexts using symbol, execution timeframe, exact setup entry price, exact stop price, and setup timestamp no later than the fill. All 13 produced exactly one matching setup context (13/13 unique matches). This is materially stronger than joining a generic hourly snapshot to a later fill timestamp.

| Case | Setup UTC | Fill lag | Outcome | Engine flow 1H/4H | Engine 1H raid flag | Latest independent 5m candidate close-break before setup | Age at setup | Body / ATR |
|---|---|---:|---|---|---:|---|---:|---:|
| B01 ETH | Apr 03 21:25 | 5m | WIN | BEAR / BEAR | yes | Apr 03 18:50 | 155m | 0.72 |
| B02 BTC | Mar 30 19:30 | 45m | LOSS | BEAR / BULL | yes | Mar 30 11:00 | 510m | 0.50 |
| B03 BNB | Apr 06 04:00 | 120m | BE | BULL / BULL | yes | Apr 06 03:30 | 30m | 4.11 |
| B04 AVAX | Mar 07 13:00 | 5m | LOSS | BEAR / BEAR | yes | Mar 07 01:15 | 705m | 0.78 |
| B05 SOL | Mar 13 13:30 | 15m | WIN | BEAR / BULL | yes | Mar 13 13:20 | 10m | 1.78 |
| B06 ETH | Apr 25 13:00 | 15m | BE | BULL / BEAR | no | Apr 25 11:50 | 70m | 0.62 |
| B07 LINK | Mar 09 01:20 | 10m | BE | BEAR / BEAR | yes | Mar 08 21:35 | 225m | 0.00 |
| B08 ADA | Mar 15 01:45 | 5m | LOSS | BEAR / BULL | yes | Mar 15 01:25 | 20m | 0.63 |
| B09 AVAX | Mar 16 08:00 | 300m | WIN | BULL / BEAR | no | Mar 16 07:30 | 30m | 0.41 |
| B10 ETH | Apr 26 22:15 | 30m | WIN | BEAR / BEAR | yes | Apr 26 16:10 | 365m | 0.76 |
| B11 BNB | Mar 30 01:30 | 15m | BE | BEAR / BEAR | yes | Mar 30 00:25 | 65m | 0.25 |
| B12 AVAX | Apr 21 00:50 | 105m | LOSS | BEAR / BEAR | yes | Apr 21 00:45 | 5m | 0.15 |
| B13 XRP | Apr 19 15:00 | 150m | SWIN | BULL / BEAR | no | Apr 19 04:50 | 610m | 0.74 |

The independent 5m close-break shown is the latest candidate from the three pivot-sensitivity variants (K=2/3/5) before the actual setup timestamp. It is descriptive, not a chosen entry filter. The timestamp and ATR ratio can differ by pivot span; that sensitivity is material and is retained rather than selecting whichever variant best fits the outcome. The candidate close-break is not automatically a textbook MSS: it is a close through a previously confirmed opposing wick pivot after a candidate sweep/reclaim sequence.

### Immediate case-level observations

- The latest 5m candidate close-break was only 5–30 minutes old in B03, B05, B08, B09 and B12. Outcomes split across BE, WIN, LOSS, WIN and LOSS. Freshness alone is not enough.
- B03 and B05 had the strongest fresh candidate displacement in this subset (4.11 ATR and 1.78 ATR body respectively); B08 had 0.63 ATR and lost. B12 had a very recent but small 0.15 ATR body and lost. These are observations, not a proposed ATR threshold.
- B01's latest 5m candidate close-break was already 155 minutes old at setup; B02's 510 minutes; B04's 705 minutes. The engine still had an active 1H raid boolean in all three, although the candidate break was not a fresh execution event.
- B09 and B13 had engine 1H raid flag false while the independent pivot ledger still contained earlier confirmed SSL sweep/reclaim episodes. The two methods refer to different objects and freshness states; neither should be silently substituted for the other.
- A setup can be drawn well before its fill. B09's setup was drawn five hours before its fill; B03 two hours before; B12 105 minutes before. The engine's narrative is explicitly a setup-time snapshot, not necessarily a fill-time refresh. This distinction must be considered in execution and invalidation review.

This table is the first defensible setup-time join between engine narrative and independent OHLCV events. It still does not establish the full ICT interpretation, external/internal liquidity hierarchy, or profitability. The next comparison is to recover the exact engine setup index and box UIDs at each of these 13 setup moments, then test whether the resting entry remained valid through the fill delay.


### Setup gate index: exact 13/13 confirmation

The instrumentation was extended to capture the engine's actual `Setup.gate_idx` after `_seek_setup` constructs the Setup object. This is the canonical `setup_completion_idx` exported in each trade, not the later execution-canvas bar index.

Run 48598048774 completed successfully:
- Artifact ID: `16429919284`
- SHA256: `e80057c302eb7759583502a1e4ae15f8b81f070043c80c6318c419eafdd573bd`

Cross-checking its 1,323 setup contexts against the 13 blind trade records using symbol, execution timeframe, exact entry/stop and `setup_completion_idx` produced **13/13 exact unique matches**. This resolves the three apparent index discrepancies from the earlier instrumentation: those were execution-canvas current-bar indices, not the Setup gate index. The setup timestamps and narrative fields were correct; the index field was the part that needed correction.

A combined same-run workflow is now in progress so the raw-OHLC replay, engine tape, setup contexts and actual engine tradebook are generated from one identical checkout/run before the comparator emits the final reconciliation. This removes any remaining cross-run ambiguity.


## Same-run reconciliation — first end-to-end pass succeeded

The new combined workflow generated the independent raw-OHLC ledger, the live engine event tape, exact setup-time snapshots, and the engine's own tradebook from one checkout and one execution. The comparator completed with no unmatched blind cases.

- Workflow: https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48598445134
- Artifact ID: `16429004033`
- Artifact SHA256: `084006da8c716efad253db96447a069d16b7f196a4643fa7c42f4daada7a7503`
- Same-run setup joins: 13 exact `Setup.gate_idx` matches; 0 fallback matches; 0 unmatched.
- Geometric FVG parity: 1,040/1,040 independent 1H/4H bullish and bearish FVGs exactly match engine boxes by symbol, formation timestamp and both price boundaries.
- Live engine semantics: 2,274 Blue structural promotions; all recorded as Blue-box semantic transitions to `structural=True`.
- Repeated raid records: 1H 26,585 rows, with 6,581 box/direction groups repeated (up to 20 repeats); 4H 7,233 rows, with 1,791 groups repeated (up to 13 repeats).

The case-level output is `spot-forensic-reconciliation/case_reconciliation.csv`; the aggregate is `spot-forensic-reconciliation/summary.json`. The engine and independent raw data are both retained in the same artifact for auditability.

The combined pass confirms that the geometric FVG calculation is sound in the sampled windows, while the higher-level semantic problems remain: a single box can produce repeated raid records; Blue structural promotion is not itself proof of a structure break; and green OB-candidate zones are coupled to bullish FVG creation rather than independently validated as the last opposing candle of a BOS-causing displacement leg.

The follow-up combined workflow adds 13 setup-time chart overlays with independent candidate pivot, sweep/reclaim, MSS-like close-break and geometric FVG annotations. Those marks remain explicitly provisional and are not used to modify the strategy.


## Raid-state semantics confirmed directly in the running source

A focused re-read of `ChartCanvas._read_narrative` confirms the repeated-event mechanism:

- On every completed bar, the engine loops over every still-ACTIVE Red box and appends a BSL raid record whenever `high > red.y_top` and `close < red.y_top`.
- It similarly loops over every still-ACTIVE Blue box and appends an SSL raid record whenever `low < blue.y_bottom` and `close > blue.y_bottom`.
- The stored production event is only `{idx, time}`; it does not preserve the triggering box UID, price boundary, or a distinct pool/episode identifier.
- `raid_low_reclaimed()` returns true whenever the latest SSL raid index is later than `last_red_break_idx` (or no Red break exists). It has no elapsed-time freshness, no per-box lifecycle, and no requirement that a new structural event has formed after the prior raid.
- `raid_high_failed()` uses the analogous comparison against the last Blue chop.

This explains the live-tape repetition counts. Repeated touches of one active boundary are being appended as new raid observations, and the latest interaction can keep the narrative flag true. That is not equivalent to a newly identified, independent liquidity pool being swept and reclaimed.

### Correct design direction — preserve observations, separate event identity

Do not simply suppress repeated bars or impose an arbitrary N-bar timeout. Keep the raw interactions, but model distinct layers:

1. **Pool identity:** stable box/pivot ID, price level, timeframe, creation and invalidation.
2. **Interaction:** each wick-through and close-back event, with its own timestamp and extreme.
3. **Episode state:** whether the pool is untouched, breached, reclaimed, retested, invalidated or consumed; repeated touches remain attached to the same pool/episode unless a causal re-arming event occurs.
4. **Narrative freshness:** a prior raid must not be treated as fresh merely because the same active boundary was touched again. Freshness should be tied to a new confirmed structural sequence and the pool's lifecycle, not an arbitrary bar count.

This preserves potentially useful repeated tests while preventing a stale internal box from masquerading as fresh external sell-side liquidity.


## Annotated independent chart pack — 13 setup-time cases generated

The combined workflow now renders a second chart pack with independent candidate annotations, separate from the original candle-only blind charts. Each case has four panels (4H, 1H, 15M, 5M), cut at the exact engine setup timestamp. It overlays:
- latest candidate SSL/BSL wick-pivot levels for K=2/3/5;
- candidate close-break/MSS-like timestamps and body/ATR labels;
- recent geometric bullish/bearish FVG zones;
- the planned entry and initial stop;
- the actual fill timestamp and delay in the title, without showing post-setup candles.

All marks are explicitly labeled as candidates; this is a forensic visualization, not an automated ICT certification.

- Successful run: https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48598943354
- Artifact ID: `16430671438`
- SHA256: `1d3d85781d197ec785b3e9e8da7c38293c689b917f6957dbf17f1fcefafa818a`
- 13 annotated four-timeframe PNGs plus a per-case event CSV and manifest.

The visual overlays make an important distinction visible: a nearby FVG or a candidate MSS line does not automatically mean the long thesis is intact. Setup-to-fill delay ranges from 5 minutes to 5 hours in this subset, so the market can materially change after the engine draws the setup. That resting-order interval must be audited separately from the setup-time narrative.


### Engine flow and independent liquidity-level reconciliation

The same-run tape now exports the exact Red-box and Blue-box state transitions that feed `ChartCanvas.flow()`:

- `RED → BROKEN` updates the engine's custom bullish break index.
- `BLUE → DEAD` updates the engine's custom bearish chop index.
- The latest of those two transition indices determines the engine's `BULL/BEAR` flow label.

The 13 setup snapshots are internally consistent with this custom state machine. This is a positive implementation finding: the flow label is not random or detached from its recorded box transitions. But these are **custom box-state transitions**, not independently validated classic BOS/CHoCH.

The exact engine raid-box geometry also demonstrates why `raid_low_1h` must not be read as a classic SSL flag:

- In 7/13 setups, the last engine SSL raid timestamp mapped to multiple active Blue box UIDs (between 2 and 13 boxes on the same timestamp).
- Comparing every mapped box range with the latest independent 1H wick-pivot SSL levels from K=2/3/5, 6/13 cases had **no** independent pivot level inside any of the engine boxes; 7/13 had at least one overlap.
- Examples of non-overlap include B01, B02, B03, B04, B06, B12 and B13. Examples with at least one overlap include B05, B07, B08, B09, B10 and B11.

This is not automatically a defect: an internal imbalance box can be a legitimate reference object of its own. The defect is semantic ambiguity if the resulting boolean is interpreted as a fresh external swing-liquidity raid. The perception layer must preserve the reference-object type and box UID, rather than flattening all of these into a generic `raid_low` label.


**Pivot-sensitivity cross-check:** the latest 5m candidate close-break timestamp agreed across all three independent pivot spans (K=2, K=3 and K=5) in only 4/13 cases: B01, B03, B05 and B08. B09 agreed on K=2/K=3 but differed on K=5; the remaining cases had different latest timestamps across spans. This is why the case table's "latest candidate" is a compact descriptive summary only. The complete per-span times, pivot IDs, reclaim times and ATR descriptors remain in the reconciliation CSV; no single K value is promoted as the correct universal swing definition.


## Legacy perception package — future leakage reproduced

The existing SMC V5 perception module was not adopted blindly. An adversarial CI test kept all OHLC through a fixed cutoff unchanged and altered only later bars. The module changed 16/100 already-confirmed swing records: `clean_air_bars` and `mitigated` changed in 16, and `structural_weight` changed in 5. With the default 60-swing output cap, 12 earlier confirmed swings disappeared from the full-history result compared with the prefix result.

- Audit run: https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48600939142
- Artifact: `16431698141`
- Verdict: `future_invariance_pass=false`

Full source audit and exact reuse decision: [HALAL_SPOT_LEGACY_PERCEPTION_ENGINE_REUSE_AUDIT.md](HALAL_SPOT_LEGACY_PERCEPTION_ENGINE_REUSE_AUDIT.md). The old package remains untouched; its useful ideas can be rebuilt incrementally, but its current swing attributes are not safe as causal evidence.


## Evidence graph export — first 13-case build succeeded

The independent event ledger is now adapted into 13 decision-time evidence graphs. Each graph preserves pivot occurrence versus confirmation time, pool identity versus interaction identity, separate breach/reclaim events, candidate close-break lineage, candidate origin zones, and geometric FVG facts.

- Successful integrated run: https://github.com/jfjdjdieifne/TRADING-BOT/actions/runs/48601679622
- Artifact ID: `16433295019`
- 264,754 evidence events; 167,774 temporal/context relations; 167,518 claims across the 13 case snapshots.
- Every graph is cut at its exact setup time and deliberately outputs `NO_TRADE`; no execution rule is attached.
- Temporal `PRECEDES` edges are kept separate from `CAUSED`; the graph does not turn sequence into causation.

Architecture and implementation details: [HALAL_SPOT_MARKET_PERCEPTION_ARCHITECTURE.md](HALAL_SPOT_MARKET_PERCEPTION_ARCHITECTURE.md).


## Scope-integrity check

A GitHub commit comparison from the frozen working baseline `387fd216e53df542728996cf9206d7477dfc380e` to the current working branch reports 145 commits ahead and 27 changed paths; **all 27 paths are newly added files**. No existing strategy source, V60 file, data file or execution rule was modified in this forensic/perception work.
