# Project brief: lahore-smog-attribution

Status: **draft, waiting for Ali's approval at Checkpoint 2.1.** No code is written until the question, hypotheses and method below are approved or changed.

## Question

How much of the day-to-day variation in Lahore's winter PM2.5 is explained by crop-residue fires upwind, after accounting for weather?

## Hypotheses

- **H1.** Upwind fire counts add explanatory power beyond weather. A model with weather and fire features has lower out-of-sample error than the same model with weather only.
- **H2.** The effect is lagged by 1 to 3 days. Fire features from days t-1 to t-3 explain more than same-day fires.
- **H3.** The effect is concentrated in October to December. The per-fire effect estimated for those months is larger than for January and February.

## What counts as "no effect"

- H1 is not supported if the 95% block-bootstrap confidence interval for the improvement in MAE (fire model vs. its weather-only twin) includes zero for every model family.
- H2 is not supported if the lagged coefficients are not larger than the same-day coefficient, or their intervals overlap zero.
- H3 is not supported if the interval for the October to December effect overlaps the interval for January and February.
- The placebo check (fires in downwind sectors) must show an effect close to zero. If downwind fires "explain" PM2.5 as well as upwind fires, the upwind result is probably picking up season, not smoke transport, and I will report it that way.

## Data

| Source | What | Period | Access |
|---|---|---|---|
| sentinel-aq (own project) | Verified hourly PM2.5, only location-days marked complete or revised | US Diplomatic Post (OpenAQ 8664): 2019-05-23 to 2025-03-04. Model Town AirGradient (OpenAQ 4568423): from 2025-05-30 | Local export from the sentinel-aq database |
| NASA FIRMS | VIIRS S-NPP and NOAA-20 active fires (375 m), with confidence and fire radiative power (FRP) | Same years as PM2.5 | FIRMS area API, free MAP_KEY |
| Open-Meteo historical (ERA5) | Hourly wind speed and direction at 10 m and 100 m, temperature, relative humidity, precipitation, boundary-layer height for Lahore | Same years | Free API, no key |

**Headline station:** the US Diplomatic Post reference monitor, winters 2019-20 to 2024-25 (6 winters).

**Second station:** Model Town covers only winter 2025-26 and never overlaps the US Post in time. It is a check on a different winter, not a same-day comparison. A low-cost sensor also reads differently from a reference monitor, so I will compare patterns, not absolute levels.

**Daily rule (proposed):** a day is used if it has at least 18 of 24 valid hours (75%), in Pakistan Standard Time (UTC+5).

## Method

1. **Fire features.** Rings around Lahore (proposed 0-100, 100-250, 250-500 km) and 16 direction sectors. A fire is "upwind" on day t if its bearing from Lahore is within a tolerance (proposed ±30°) of the direction the day's mean wind comes from. Count fires and sum FRP per ring. Ring sizes and tolerance are config values.
2. **Lags.** Fire features for days t-1, t-2 and t-3.
3. **Weather features.** Daily mean wind speed (10 m, 100 m), wind direction as sine and cosine, temperature, relative humidity, precipitation, mean and minimum boundary-layer height.
4. **Calendar.** Day of year (as sine and cosine) and weekday.
5. **Leakage rule.** No feature for day t may use data from after day t. Tested automatically.

## Models

- Baselines: B1 seasonal climatology, B2 weather-only linear regression, B3 weather-only gradient boosting.
- Fire models: B2 and B3 with fire features added (their "twins").

## Evaluation

- Blocked time-series cross-validation with one winter per fold (leave-one-winter-out). Never random splits, because neighbouring days are strongly correlated.
- MAE, RMSE and R² per model, and the improvement of each fire model over its weather-only twin, with 95% block-bootstrap confidence intervals (blocks of 7 days).
- **Effect size:** from the linear model with weather controls, the change in PM2.5 per additional 100 upwind fires, with its interval, by lag and by month.

## Robustness checks

- Other ring sizes and wind tolerances.
- Excluding Diwali and Eid days (fireworks).
- Model Town sensor, winter 2025-26.
- Placebo: the same features built from downwind fires.

## Known limits (before seeing any results)

- This is an association, not proof of cause. Wind direction helps, but it is not a randomised experiment.
- VIIRS misses small fires and fires under cloud or thick smoke, which is common exactly in smog season.
- One city and mostly one monitor.
- Daily mean wind at Lahore is a rough stand-in for the real path of air over 100 to 500 km.

## Open choices for Ali (Checkpoint 2.1)

1. Approve, change or reject the question and H1 to H3.
2. Minimum hours per day: 18 of 24, or something else?
3. Ring sizes (0-100, 100-250, 250-500 km) and wind tolerance (±30°).
4. Winter definition: October to February, or only October to January?
5. Is the Model Town check worth keeping given that it covers a different winter?
