# Lahore Smog Attribution

How much do crop fires explain winter smog?

**Ali Moiez** | Data analysis study, 2026

[Download as PDF](Project_Report.pdf) | [Repository](https://github.com/Alimoiez22/lahore-smog-attribution)

I tested whether crop fires upwind of Lahore explain day-to-day changes in winter PM2.5 once the weather is accounted for. In the planned test, they did not measurably improve prediction. There is a same-day link, but part of it may be shared weather.

| 644 | +2.4 | +0.6 | -1.5 to 2.9 |
|---|---|---|---|
| winter days studied | µg/m³ per 100 more fires, same day | µg/m³ gain in prediction | 95% range of that gain |

## The problem

Crop fires are often blamed for Lahore's winter smog, but calm, dry weather brings both fires and trapped pollution. The question is how much is left for fires once the weather is taken into account.

## Results

| Test | Result | 95% range |
|---|---:|---|
| Prediction gain from adding fires (µg/m³) | +0.6 | -1.5 to 2.9 |
| Same-day link per 100 more upwind fires (µg/m³) | +2.4 | 0.9 to 3.9 |
| Same link for downwind fires, a check | +1.1 | -0.0 to 2.2 |

The range for the prediction gain includes zero, so fires did not measurably help. Smoke should not come from downwind, yet those fires show a weaker link too. Part of the same-day link may therefore be shared weather.

A later check found that the result for fires on earlier days depends on four days around 6 November 2019, when a record fire count met rain. That check came after seeing the data, so it is a lead to follow, not a finding.

## Charts

![Link between upwind fires and PM2.5, by days before](../experiments/results/fig_effect_by_lag.png)

*Link between upwind fires and PM2.5, by days before*

## Data

Hourly PM2.5 at the US Diplomatic Post from my Sentinel-AQ pipeline (winters 2019 to 2024), NASA FIRMS satellite fire detections and weather data by Open-Meteo.com.

## Tools

| Tool | What it does here | Why this one |
|---|---|---|
| pandas, NumPy | Daily table of PM2.5, weather and fires | Enough for daily data |
| NASA FIRMS (VIIRS) | Fire detections from two satellites | Free, daily and covers both Punjabs |
| Open-Meteo (ERA5) | Wind, temperature, humidity, rain, boundary-layer height | Free archive, and wind at 100 m is less affected by the city surface |
| scikit-learn | Linear and gradient boosting models, with and without fires | Shows whether fires improve prediction on a winter the model has not seen |
| statsmodels | Regression with Newey-West errors | Neighbouring days are correlated, and ordinary errors would look too certain |
| pytest, ruff, mypy, GitHub Actions | Tests and CI | Run on every push |

## How I built it

1. **Write the question and the "no effect" rules first,** before any fire or PM2.5 data was downloaded.
2. **Collect three sources** and record the size, dates and SHA-256 of each file.
3. **Count fires upwind.** For each day, count the fires lying within ±30° of where the wind comes from, in three distance rings.
4. **Compare twin models,** weather only against weather plus fires, leaving out one winter at a time.
5. **Run a placebo** with fires downwind. Smoke cannot come from there, so an equal effect would mean something else is at work.
6. **Report the result as it came out,** and keep later checks apart from the planned ones.

## Problems found and how they were handled

| Problem | How it showed up | What fixed it |
|---|---|---|
| Random splits would leak | Neighbouring days look alike, so a random test day is nearly a copy of a training day | Each test winter is left out completely, and intervals resample 7-day blocks |
| A link could be just shared weather | Calm, dry days bring both fires and trapped pollution | The downwind placebo shows a weaker same-day link, so the report says part of the effect may be weather |
| Four days changed the answer | Around 6 November 2019 a record 5,663 upwind detections coincided with rain, and a linear model cannot handle that | Extra checks without those days are reported, but labelled as made after seeing the data |
| Averaging wind direction | The plain average of 359° and 1° is 180°, the opposite direction | Wind is averaged as vectors |
| Downloads broke halfway | Network drops and low memory stopped the data step | Requests retry after connection errors, and the plotting library loads only when a figure is drawn |
| The monitor's data has no stated licence | It cannot be republished safely | No raw data is committed. A manifest records exactly which files were used |

## Limits

- This shows association, not cause.
- Satellites miss small fires and fires under cloud or smoke.
- One city and mostly one monitor.
- The result is sensitive to a few extreme days.

## How this was built

I reviewed the question, hypotheses and core design choices at checkpoints. The code, analysis runs and first drafts were written with Claude Code.

---

Report drafted in December 2026 with an AI assistant (Claude) from this repository's documentation and result files.
