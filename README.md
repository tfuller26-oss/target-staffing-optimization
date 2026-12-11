# Target Checkout and Drive Up Staffing

Trevor Fuller | Final Project Phase 1

This project compares weekly payroll and same-half-hour guest service for 120 feasible staffing schedules at a representative Target store. Each schedule faces the same synthetic forecast, roster, and availability. A Pareto comparison identifies schedules for which higher service requires higher spending.

![Three-panel chart of staffing decisions and the payroll-service frontier](images/pareto_frontier_analysis.png)

## Results

- **34 efficient schedules and 86 dominated schedules.** The efficient alternatives range from **$2,760 at 58.4% service** to **$4,144 at 87.6% service**.
- **Balanced option.** S115 delivers **81.0%** same-half-hour service at **$3,730** in weekly wages.
- **Equity option.** S071 delivers **75.3%** service at **$3,440** and has the smallest gap between the normalized payroll and service scores.
- **Avoidable cost.** Replacing S039 with S117 saves **$274** and serves **27 more guests** within their arrival half-hour.

## Method

The notebook reconstructs half-hour staffing from each schedule. It validates a $4,500 weekly payroll cap, employee availability, a 40-hour weekly limit, role qualifications, one worker per service as a minimum, nonoverlapping assignments, and contiguous shifts of four to eight hours. Weekly cost equals paid hours times hourly wages. Service is the share of all forecast arrivals that the scheduled staff can serve in the arrival block. Capacity is modeled as eight checkout guests or five Drive Up guests per worker per half-hour.

A schedule is dominated if another feasible schedule costs no more and serves at least as many guests, with a strict improvement on one or both objectives. Strategy scoring normalizes payroll savings and service on a common scale. The model evaluates the frontier of these 120 schedules and uses a limited set of shift templates. It covers one synthetic week, assumes fixed service rates, and omits queue carryover and breaks.

## Run the analysis

Use Python 3.11 or 3.12. Run these commands from the repository directory.

```bash
python -m pip install -r requirements.txt
jupyter lab optimization_engine.ipynb
```

Choose **Restart Kernel and Run All Cells**. The notebook loads the included CSV inputs, rebuilds the 120-row analysis table in `data/schedule_scenarios.csv`, and writes the exploration and frontier figures to `images/`. To recreate the synthetic inputs, run `python generate_data.py` before running the notebook.

| Path | Contents |
| --- | --- |
| `optimization_engine.ipynb` | Validation, Pareto calculations, five strategies, visualizations, and business findings |
| `generate_data.py` | Fixed-seed generator for the forecast, staff roster, and schedules |
| `data/` | Input CSVs, scenario metrics, source documentation, and generation brief |
| `images/` | Exploration chart and three-panel frontier analysis |

The next phase can use this frontier to make recommendations under different payroll or service targets.
