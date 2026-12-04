# lahore-smog-attribution

How much of the day-to-day variation in Lahore's winter PM2.5 is explained by crop-residue fires upwind, after accounting for weather?

**Status: in progress.** The question, hypotheses and method are fixed ([docs/PROJECT_BRIEF.md](docs/PROJECT_BRIEF.md)); the pipeline and tests are built; the fire and PM2.5 data are not downloaded yet, so there are **no results yet**. The main result and its number will go here once they come out of `make results`.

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
```

## Method in short

Fires are counted per day in rings around the US Diplomatic Post (0-100, 100-250, 250-500 km) when they lie within ±30° of the direction the day's wind comes from. Models with and without these fire counts are compared with leave-one-winter-out cross-validation, and a downwind-fire placebo checks that the result is about smoke transport, not season. Details and every design decision: [docs/PROJECT_BRIEF.md](docs/PROJECT_BRIEF.md), [docs/DECISIONS.md](docs/DECISIONS.md). Related studies: [docs/RESEARCH.md](docs/RESEARCH.md).

## Limitations

- Association, not proof of cause.
- VIIRS misses small fires and fires under cloud or smoke.
- One city, mostly one monitor; daily wind at one point is a rough stand-in for the real air path.
