# Decisions

Each design choice, the alternatives, the reason, and its status. "Proposed" means Claude suggested it and Ali has not reviewed it yet. "Reviewed by Ali, <date>" means Ali accepted or changed it at a checkpoint; his reason is quoted in his words.

| # | Decision | Alternatives | Reason | Status |
|---|---|---|---|---|
| D1 | Research question: share of day-to-day winter PM2.5 variation in Lahore explained by upwind crop fires, after weather | Seasonal totals only; source apportionment with chemistry | Daily data and public sources make a weather-adjusted daily estimate possible without chemical measurements | Reviewed by Ali, 2026-12-05: "ok all" (Checkpoint 2.1) |
| D2 | Hypotheses H1 to H3 and the "no effect" criteria in PROJECT_BRIEF.md | Single hypothesis (any effect) | Lag and month structure are where earlier studies disagree | Reviewed by Ali, 2026-12-05: "ok all" (Checkpoint 2.1) |
| D3 | A day counts if it has at least 18 of 24 valid hours (PKT, UTC+5) | 12 of 24; 20 of 24 | 75% keeps most days while avoiding means built from half a day | Reviewed by Ali, 2026-12-05: "ok all" (Checkpoint 2.1) |
| D4 | Rings 0-100, 100-250, 250-500 km; upwind tolerance ±30°; other values as robustness | One 500 km circle; trajectory model (HYSPLIT) | Simple, testable, and close to the distances in Cusworth et al. (2018); HYSPLIT is out of scope for v1 | Reviewed by Ali, 2026-12-05: "ok all" (Checkpoint 2.1) |
| D5 | Winter = October to February | October to January | Covers the burning season (Oct-Nov) and the stagnant months after it, so H3 can be tested | Reviewed by Ali, 2026-12-05: "ok all" (Checkpoint 2.1) |
| D6 | Keep Model Town as a check on winter 2025-26 only | Drop it | It is the only second station; it tests whether the pattern holds in a different winter and on a different sensor | Reviewed by Ali, 2026-12-05: "ok all" (Checkpoint 2.1) |
| D7 | Leave-one-winter-out cross-validation; 7-day block bootstrap for intervals | Random K-fold; expanding window | Neighbouring days are correlated; random splits would leak | Reviewed by Ali, 2026-12-05: "ok all" (Checkpoint 2.1) |
| D8 | Upwind test uses the wind's "from" direction at 100 m, daily vector mean | 10 m wind; hourly matching | 100 m wind is less affected by the city surface; vector mean avoids the 359°/1° averaging error | Proposed |
| D9 | VIIRS detections with confidence "low" are dropped; "nominal" and "high" kept | Keep all | Low-confidence VIIRS detections include many false positives (sun glint, hot surfaces) | Proposed |
| D10 | Fire counts are VIIRS detections from S-NPP and NOAA-20 together, not de-duplicated fires | Keep one satellite; spatial-temporal de-duplication | Both satellites pass at similar times every day, so double counting is roughly constant and scales the effect rather than biasing day-to-day comparisons; de-duplication adds its own choices | Proposed |
| D11 | Same-day fires (lag 0) are included next to lags 1-3 | Lags 1-3 only | H2 needs same-day fires as the comparison point; VIIRS overpasses (~01:30 and ~13:30 local) fall inside the same PKT day, so no future data is used | Proposed |
| D12 | Diwali robustness check drops each Diwali (dates from timeanddate.com, config/holidays.csv) and the day after; no Eid falls in Oct-Feb 2019-2026, so no Eid days are dropped | Diwali day only; ±2 days | Fireworks are at night, so they mostly raise the next day's mean; Eid dates were checked and are all March to August | Proposed |

## Post-hoc checks (added after the first results were seen)

These were chosen after looking at the results, so they are exploratory. They do not replace the pre-registered analysis above.

| # | Decision | Alternatives | Reason | Status |
|---|---|---|---|---|
| D13 | Re-run the forecast comparison with log(1 + fire count) | Cap counts; leave as is | Early November 2019 has daily upwind counts up to 5,663, about five times any other winter; the linear model extrapolates badly on it | Post-hoc. Running it approved by Ali, 2026-12-09: "Yes, do both" |
| D14 | Re-run the forecast comparison and the effect regression without winter 2019 | Drop only the extreme days | Same reason as D13; shows whether the headline depends on one winter | Post-hoc. Running it approved by Ali, 2026-12-09: "Yes, do both" |
| D15 | Forecast comparison with fires from lags 1-3 only | Add same-day fires to the forecast models | Claude first said the forecast models left out same-day fires; that was wrong (they use lags 0-3). The useful opposite check is a true forecast setting, where same-day fires are not yet known | Post-hoc. Substituted by Claude for the check Ali approved on 2026-12-09, because that check turned out to be unnecessary; not yet reviewed by Ali |
| D16 | Diagnostic: drop only 6-9 November 2019 from the effect regression | Drop the whole winter (D14) | D14 changed the result; this tests whether one event (6 Nov: 5,663 upwind detections, wind from the south-south-east, then 2.2 and 13.2 mm of rain) explains it | Proposed (post-hoc diagnostic) |
