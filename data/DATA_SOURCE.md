# Synthetic data for a representative Target store

The parameters come from Trevor Fuller's final project proposal. ChatGPT helped turn that brief into a reproducible Python generator. The companion prompt records the generation brief, and the checked-in generator produces the CSVs deterministically with seed 261211. The files represent modeled inputs and schedules for one fictional store.

| File | Grain | Contents |
| --- | --- | --- |
| `demand.csv` | One row per half-hour block | Checkout and Drive Up forecasts for seven days |
| `roster.csv` | One row per fictional employee | Qualifications and hourly wage |
| `availability.csv` | One row per available employee-day | Start and end of the availability window |
| `shifts.csv` | One row per assigned shift | Schedule ID, employee, day, start, end, and service role |
| `schedule_scenarios.csv` | One row per weekly schedule | Staffing hours, payroll, guests served, and service rates calculated by the notebook |

Days run from 0 (Monday) to 6 (Sunday). Blocks start at 0 at opening and end at 24 at closing. End blocks are exclusive. The generator uses six-hour minimum-coverage shifts and four-hour supplemental shifts, with at most one shift per person per day. The 120 schedules model different staffing decisions under the same demand, roster, and availability.
