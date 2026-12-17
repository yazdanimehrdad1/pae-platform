# Load forecast

Per-site forecast of the **site's total load** (kW, 15-minute intervals, 72 h ahead), built
from the history of one point the site admin chooses. Lightweight on purpose: no ML, no weather.

## Source point
An admin picks one point per site in web-plusdas (site dialog → "Load forecast"):
`PUT /api/v1/sites/{id}/load-forecast/source` with `{device_id, point_id}`. It may be a native
point (a meter's active power) or a virtual point. The unit must be W, kW or MW; consumption is
positive. A sign flip or a sum of several meters is done with a virtual point in backend-ot.
The choice is stored in this service's Postgres (`load_forecast_sources`, migration 009).

## Method: similar-day profile (`similar_day.py`)
For each 15-minute slot ahead: the mean of the same slot on the last `LOAD_FORECAST_WEEKDAY_DAYS`
weekdays (10) or `LOAD_FORECAST_WEEKEND_DAYS` weekend days (4), in the site's timezone.
- Only whole past days count (today is skipped); a day needs 90 % of its slots measured.
- A day type with no history borrows the other, so a new site still gets a forecast.
- Holidays are not handled yet (marked in `is_weekend`).

## Layering
- `service.py` (`LoadForecastService`): the facade routers and the `get_load_forecast` tool call.
- `interfaces/load_history_source.py` ← `services/backend_ot/load_history.py`: reads the point's
  timeseries in weekly chunks and averages into 15-minute kW means.
- `interfaces/load_forecast_repository.py` ← `services/postgres/load_forecast_repository.py`:
  sources and runs; runs are stored and pruned like the PV forecast (as-forecast reads).
- Refresh: `utils/refresh_job.py::forecast_refresh_job` (shared with PV), every
  `LOAD_FORECAST_REFRESH_INTERVAL_MINUTES` (60); choosing a source also refreshes that site.

## API
| Route | Who |
|---|---|
| `GET /api/v1/sites/{id}/load-forecast/series?start&end` | site access |
| `GET /api/v1/sites/{id}/load-forecast/source` | site access |
| `PUT` / `DELETE /api/v1/sites/{id}/load-forecast/source` | site admin |
| `POST /api/v1/load-forecast/refresh?site_id=` | site admin |

## Config
`LOAD_FORECAST_ENABLED`, `_HORIZON_HOURS` (72), `_REFRESH_INTERVAL_MINUTES` (60, 0 = no job),
`_LOOKBACK_DAYS` (28), `_WEEKDAY_DAYS` (10), `_WEEKEND_DAYS` (4), `_RETENTION_DAYS` (7).

## Next: temperature correction ("Option 3")
Not built. Places marked `Option 3:` in the code: fetch history temperature in
`services/backend_ot/load_history.py`, fetch forecast temperature in `service.py`, and scale
the profile in `similar_day.py`.
