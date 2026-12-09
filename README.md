# lahore-smog-attribution

How much of the day-to-day variation in Lahore's winter PM2.5 is explained by crop-residue fires upwind, after accounting for weather?

**Result (v1).** In the pre-registered analysis, upwind fire counts do not measurably improve prediction of daily winter PM2.5 once weather is included (gradient boosting: MAE gain +0.6 µg/m³, 95% CI -1.5 to 2.9). The only clear link is same-day: **+2.4 µg/m³ per 100 more upwind fires (0.9 to 3.9)**, over 644 days at the US Diplomatic Post, winters 2019-2024. A downwind placebo shows a weaker same-day link (+1.1, -0.0 to 2.2), so part of it may be shared weather rather than smoke.

A post-hoc check found that this null result for lagged fires depends on four days around 6 November 2019, when a record upwind fire count coincided with rain. Without them, fires 1 to 3 days earlier show effects of about +5 to +8 per 100 fires. Because that check came after seeing the data, it is a lead, not a finding. Full results, robustness and interpretation: [docs/REPORT.md](docs/REPORT.md).

![Effect by lag](experiments/results/fig_effect_by_lag.png)

## Data

| Source | Use | Licence |
|---|---|---|
| [sentinel-aq](https://github.com/Alimoiez22/sentinel-aq) (my verified pipeline on OpenAQ) | Hourly PM2.5, US Diplomatic Post Lahore 2019-2025; Model Town sensor 2025 | 8664: not stated, so not redistributed here; 4568423: CC BY 4.0 |
| [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/) VIIRS S-NPP and NOAA-20 | Active fires with confidence and fire radiative power, Pakistani and Indian Punjab | NASA open data |
| [Open-Meteo](https://open-meteo.com/) historical (ERA5) | Hourly wind at 10 m and 100 m, temperature, humidity, rain, boundary-layer height | CC BY 4.0 |

Raw files are not committed. `data/manifest.json` records each file's source, date range, row count and SHA-256.

## How to run

```bash
make setup                      # Python 3.12 environment with uv
cp .env.example .env            # add a free FIRMS MAP_KEY
(cd ../sentinel-aq && make up)  # start the sentinel-aq database
bash scripts/export_pm25.sh     # export verified hourly PM2.5
make data                       # download weather and fires, write the manifest
make test                       # ruff, mypy, pytest
make results                    # tables and figures in experiments/results/
make posthoc                    # post-hoc checks D13-D16 (exploratory)
```

## Method in short

Fires are counted per day in rings around the US Diplomatic Post (0-100, 100-250, 250-500 km) when they lie within ±30° of the direction the day's wind comes from. Models with and without these fire counts are compared with leave-one-winter-out cross-validation, and a downwind-fire placebo checks that the result is about smoke transport, not season. Details and every design decision: [docs/PROJECT_BRIEF.md](docs/PROJECT_BRIEF.md), [docs/DECISIONS.md](docs/DECISIONS.md). Related studies: [docs/RESEARCH.md](docs/RESEARCH.md).

## Limitations

- Association, not proof of cause.
- VIIRS misses small fires and fires under cloud or smoke.
- One city, mostly one monitor; daily wind at one point is a rough stand-in for the real air path.
- Linear fire terms are sensitive to rare extreme days (see the post-hoc section of the report).

## How this was built

I reviewed the question, hypotheses and core design choices at checkpoints. The code, pipeline, analysis runs and first drafts were written with Claude Code. [docs/REPORT.md](docs/REPORT.md) marks which interpretation I have approved, and [docs/DECISIONS.md](docs/DECISIONS.md) marks which decisions are still proposed.
