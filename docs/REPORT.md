# Do upwind crop fires explain Lahore's day-to-day winter PM2.5, after weather?

Status: results final for v1; interpretation partly reviewed (see section 6).

## 1. Question and hypotheses

Every winter Lahore's air is among the worst in the world, and crop-residue burning in Pakistani and Indian Punjab is often blamed. Weather, especially low wind and a shallow boundary layer, also traps local pollution. The question is how much day-to-day variation in winter PM2.5 at the US Diplomatic Post in Lahore is explained by fires upwind, once weather is accounted for.

- **H1.** Upwind fire counts improve out-of-sample prediction of daily PM2.5 beyond a weather-only model.
- **H2.** The effect is lagged by 1 to 3 days.
- **H3.** The effect is stronger in October-December (burning season) than in January-February.

The hypotheses, "no effect" criteria and method were fixed before any fire or PM2.5 data was downloaded ([PROJECT_BRIEF.md](PROJECT_BRIEF.md), decisions D1-D7 reviewed on 2026-12-05).

## 2. Data

| Source | Use | Coverage used |
|---|---|---|
| sentinel-aq (my pipeline on OpenAQ) | Hourly PM2.5, US Diplomatic Post (8664); Model Town (4568423) as a check | 34,528 and 11,876 verified hours; only location-days published as complete or revised |
| NASA FIRMS VIIRS S-NPP and NOAA-20 (standard processing) | Active fire detections with confidence and FRP | 893,470 and 919,457 detections in 69-78.5°E, 27.5-33.5°N, 27 Sep 2019 to 28 Feb 2026 |
| Open-Meteo ERA5 archive | Hourly wind at 10 and 100 m, temperature, humidity, rain, boundary-layer height | 56,328 hours per station |

A day counts if it has at least 18 valid hours. After that and the lag requirement, the headline sample is 644 winter days (October to February, winters 2019-2024): 143, 133, 89, 47, 134 and 139 days per winter. Winter 2022 is thin.

## 3. Method in short

Fires are counted per day in rings around the station (0-100, 100-250, 250-500 km) when they lie within ±30° of the direction the day's 100 m wind comes from (vector mean). Lags 0 to 3 days are included.

- **Prediction (H1):** a weather-only model and a weather-plus-fires twin, linear and gradient boosting, scored with leave-one-winter-out cross-validation. The difference in mean absolute error (MAE) has a 95% interval from a 7-day moving-block bootstrap (2,000 draws).
- **Effect size (H2, H3):** OLS of daily PM2.5 on weather, calendar and total upwind fires at lags 0-3 together, with Newey-West standard errors (7 lags).
- **Placebo:** the same with fires downwind of the station. Smoke cannot travel from there, so a similar effect would point to season or shared weather rather than transport.

## 4. Results (pre-registered analysis)

### 4.1 Prediction

| Model | MAE (µg/m³) | R² | MAE gain over weather twin, 95% CI |
|---|---|---|---|
| Climatology (month mean) | 74.0 | 0.17 | |
| Weather, linear | 60.5 | 0.40 | |
| Weather, gradient boosting | 57.2 | 0.43 | |
| Weather + fires, linear | 63.4 | 0.22 | -2.9 (-9.8 to 0.9) |
| Weather + fires, gradient boosting | 56.6 | 0.43 | +0.6 (-1.5 to 2.9) |

H1 is not supported: neither fire model beats its weather twin with an interval above zero. The linear fire model is worse because of early November 2019 (section 5).

### 4.2 Effect per 100 more upwind fires

| Lag (days) | Upwind, µg/m³ (95% CI) | Downwind placebo |
|---|---|---|
| 0 | +2.4 (0.9 to 3.9) | +1.1 (-0.0 to 2.2) |
| 1 | +0.7 (-1.5 to 3.0) | -0.6 (-1.6 to 0.5) |
| 2 | +0.6 (-2.0 to 3.3) | +0.8 (-0.0 to 1.5) |
| 3 | +1.2 (-1.8 to 4.2) | +0.5 (-0.3 to 1.3) |

![Effect by lag](../experiments/results/fig_effect_by_lag.png)

H2 is not supported in this analysis: only the same-day coefficient is clearly above zero. H3 cannot be judged: October-December same-day is +1.8 (0.3 to 3.4), but January-February intervals are very wide (same day -8.3 to 10.4).

### 4.3 Robustness (pre-registered)

- Without each Diwali and the day after (10 days): same day +2.4 (0.9 to 3.9). Unchanged.
- Other rings (0-50-150-300 km, 0-150-400-700 km): same day +2.3 to +2.4, all above zero.
- Narrower upwind cone (±15°): +4.7 per 100 fires. Larger per fire, but a narrower cone counts fewer fires, so it is not directly comparable.
- Model Town, winter 2025 (144 days): same day +8.0 (-0.1 to 16.1). Same direction, not significant.

## 5. Post-hoc checks

These were chosen after seeing the results (decisions D13-D16). They are exploratory and do not replace section 4.

| Check | Fire GBM gain over twin | Fire linear gain over twin |
|---|---|---|
| Log(1 + fire count) | +0.6 (-1.5 to 2.9) | +2.0 (-0.8 to 5.2) |
| Without winter 2019 | +3.6 (0.6 to 6.7) | -0.2 (-2.8 to 2.1) |
| Lags 1-3 only (true forecast) | +0.6 (-1.4 to 2.8) | -2.3 (-8.6 to 1.3) |

Effect per 100 upwind fires, by lag 0 / 1 / 2 / 3:

| Sample | Lag 0 | Lag 1 | Lag 2 | Lag 3 |
|---|---|---|---|---|
| All winters (section 4) | +2.4 (0.9, 3.9) | +0.7 (-1.5, 3.0) | +0.6 (-2.0, 3.3) | +1.2 (-1.8, 4.2) |
| Without winter 2019 (501 days) | +5.4 (0.0, 10.8) | +7.3 (2.1, 12.6) | +5.3 (1.2, 9.5) | +7.2 (2.7, 11.8) |
| Without 6-9 Nov 2019 only (640 days) | +4.1 (-0.6, 8.8) | +5.0 (0.7, 9.3) | +5.9 (1.8, 10.0) | +8.2 (3.4, 12.9) |

Leaving out any other single winter leaves the section 4 result about where it is (same day +1.8 to +2.5, lags 1-3 not significant). The change comes from one event. On 6 November 2019 the wind turned to blow from the south-south-east, over Indian Punjab, and VIIRS saw 5,663 upwind detections in the 100-250 km ring, the largest daily count in the data. Rain started the same day (2.2 mm, then 13.2 mm on 7 November) and PM2.5 fell to 53 µg/m³ on the 7th. With fire counts entering linearly, these four days pull every lag towards zero.

## 6. Interpretation

Answers 3, 6, 7 and 8 below were drafted by Claude from the results in section 4 and approved by Ali on 2026-12-09 ("Yes, do both"). Answers 1, 2 and 4 were approved on the same date, but section 5 changed what they rest on, so they are marked **pending Ali's re-review** with a revised proposal.

**Main finding** (pending re-review). In the pre-registered analysis, upwind fire counts do not measurably improve prediction of Lahore's daily winter PM2.5 once weather is included, and the only clear link is same-day (+2.4 µg/m³ per 100 upwind fires). Proposed addition: this null result depends on four days around 6 November 2019. Without them, fires 1 to 3 days earlier show positive effects of about 5 to 8 µg/m³ per 100 fires. Because that check was chosen after seeing the data, the lagged effect is a lead for further work, not a finding.

**Why same-day but not lagged** (pending re-review). Fires within 250 km can bring smoke to Lahore within hours, and both VIIRS overpasses (about 01:30 and 13:30 local) fall inside the same day. Fire counts on neighbouring days move together, and the lags enter the regression together, so they compete for the same signal. Proposed addition: section 5 suggests the missing lagged effect is at least partly caused by one rain event, not by smoke arriving only on the same day.

**The downwind placebo** (approved). The weak positive same-day placebo (+1.1, interval touching zero) suggests part of the same-day link is shared conditions rather than smoke: dry, clear, stagnant days let satellites see more fires and also trap pollution over the city. The upwind effect is larger, but the intervals overlap, so smoke transport is not proven.

**November 2019** (pending re-review). The extreme week needed a labelled check, not just a description. That check (section 5) turned out to matter more than expected.

**Comparison with earlier work** (approved). The numbers are not directly comparable with Cusworth et al. (2018), who estimated fires' share of Delhi's peak PM2.5 enhancements (7-78%) with a transport model, while this is a marginal statistical effect. The weak predictive gain fits better with Mangaraj et al. (2025), who found weak fire-PM2.5 coupling for Delhi.

**Next step** (approved). HYSPLIT back-trajectories in place of the one-point daily wind cone, which is the weakest part of the method.

**Main limitation** (approved). VIIRS cannot see fires under thick smoke or cloud, so it likely undercounts on the worst haze days, which would bias the effect towards zero. Winter 2022 has only 47 valid days.

## 7. Limitations

- Association, not proof of cause.
- VIIRS misses small fires and fires under cloud or smoke; both satellites are counted, so detections are not de-duplicated fires (D10).
- One monitor for the headline; daily wind at one point stands in for the real air path.
- Linear fire terms are sensitive to rare extreme days (section 5).

## 8. Reproduce

```bash
make setup && make data && make test && make results && make posthoc
```

`data/manifest.json` pins every input file by SHA-256. PM2.5 for the US Diplomatic Post has no stated licence, so per-day tables are not committed; only summaries are.

## How this was built

The research question, hypotheses and design choices D1-D7 were reviewed by me at checkpoints. The code, data pipeline, analysis runs and first drafts of this report were written with Claude Code (an AI coding assistant). Interpretation sections are marked by whether I approved them, and decisions still marked "Proposed" in [DECISIONS.md](DECISIONS.md) have not been reviewed yet.
