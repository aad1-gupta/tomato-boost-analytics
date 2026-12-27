# Findings

## Incrementality (details: incrementality_output.txt)
Window 6 Apr-26 Jul; four early cities treated, five not yet launched.
| Estimate | Result | 95% CI |
|---|---|---|
|City-level orders|+1.76% (1,839 orders)|+0.16% to +3.29%|
|City-level GMV|+1.45%|-0.47% to +3.40%|
|City-level incremental ROAS|0.46|-0.15 to 1.05|
|Advertiser orders (early vs later adopters)|+4.34%|+2.29% to +6.43%|
|Advertiser incremental ROAS|0.54|0.29 to 0.78|
|Naive ROAS, same cities and weeks (7d)|3.60| |

Checks: pre-trend slope difference p=0.79; placebo launch +0.4%; weather/festival controls +2.0%; excluding the adoption ramp +2.1%.
Caveats: only 9 cities. Randomisation inference gives p=0.13 for orders, so the city-level lift is weak evidence on its own. Adopters chose to buy. No sign that non-adopters lost orders (+0.9%, CI -0.8% to +2.7%).

## Week 21 (Kolkata)
GMV fell from Rs 18.95 lakh to Rs 14.99 lakh. Sessions -1.4%, orders per session -18%, AOV -2.2%.
Order attempts per session held steady, so demand was fine and checkout failed.
Cause: Android app 7.4.0, seen only in Kolkata 24-29 Aug. Its UPI payments failed 65% of the time on 25-29 Aug, against about 2% elsewhere.
Impact: about 592 lost orders and Rs 3.47 lakh, roughly 88% of the drop.

## Supporting checks for the readout
Queries are in analysis/extra_checks.sql and the output is in docs/extra_checks_output.txt. They cover repeat-customer share (7.6%), conversion by campaign objective (6.3% orders vs 6.5% visibility), click rate by bid band (flat at 2.3 to 2.4%) and over-budget billing (1,330 campaign-days, about Rs 69,000).
