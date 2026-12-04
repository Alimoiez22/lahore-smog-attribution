#!/usr/bin/env bash
# Export verified hourly PM2.5 from the sentinel-aq warehouse.
# Needs the sentinel-aq database running (in ../sentinel-aq: `make up`).
#
# Only location-days that sentinel-aq published as 'complete' or 'revised' are exported.
# ts_utc in sentinel-aq is the END of the measured hour, so the hour is labelled by its
# start in Lahore time (PKT, UTC+5): hour_local = (ts_utc - 1 hour) at Asia/Karachi.
set -euo pipefail

OUT="$(cd "$(dirname "$0")/.." && pwd)/data/raw/pm25_hourly_sentinel_export.csv"
mkdir -p "$(dirname "$OUT")"

docker exec -i sentinel-db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -q' >"$OUT" <<'SQL'
\copy (
  SELECT f.location_id,
         to_char((f.ts_utc - interval '1 hour') AT TIME ZONE 'Asia/Karachi', 'YYYY-MM-DD HH24:00') AS hour_local,
         f.value AS pm25
  FROM wh.fact_measurement_hourly f
  JOIN ops.publication_status s
    ON s.location_id = f.location_id
   AND s.local_date  = f.source_date
   AND s.parameter   = f.parameter
  WHERE f.parameter = 'pm25'
    AND f.location_id IN (8664, 4568423)
    AND s.status IN ('complete', 'revised')
  ORDER BY f.location_id, f.ts_utc
) TO STDOUT WITH CSV HEADER
SQL

echo "wrote $(($(wc -l <"$OUT") - 1)) rows to $OUT"
