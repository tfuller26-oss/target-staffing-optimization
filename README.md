# Target Checkout and Drive Up Staffing

Trevor Fuller | Final Project Phases 1 and 2

This project compares weekly payroll and same-half-hour guest service for 120 feasible staffing schedules at a representative Target store. Each schedule faces the same synthetic forecast, roster, and availability. A Pareto comparison identifies schedules for which higher service requires higher spending.

![Three-panel chart of staffing decisions and the payroll-service frontier](images/pareto_frontier_analysis.png)

## Phase 1 results

- **34 efficient schedules and 86 dominated schedules.** The efficient alternatives range from **$2,760 at 58.4% service** to **$4,144 at 87.6% service**.
- **Balanced option.** S115 delivers **81.0%** same-half-hour service at **$3,730** in weekly wages.
- **Equity option.** S071 delivers **75.3%** service at **$3,440** and has the smallest gap between the normalized payroll and service scores.
- **Avoidable cost.** Replacing S039 with S117 saves **$274** and serves **27 more guests** within their arrival half-hour.

## Method

The notebook reconstructs half-hour staffing from each schedule. It validates a $4,500 weekly payroll cap, employee availability, a 40-hour weekly limit, role qualifications, one worker per service as a minimum, nonoverlapping assignments, and contiguous shifts of four to eight hours. Weekly cost equals paid hours times hourly wages. Service is the share of all forecast arrivals that the scheduled staff can serve in the arrival block. Capacity is modeled as eight checkout guests or five Drive Up guests per worker per half-hour.

A schedule is dominated if another feasible schedule costs no more and serves at least as many guests, with a strict improvement on one or both objectives. Strategy scoring normalizes payroll savings and service on a common scale. The model evaluates the frontier of these 120 schedules and uses a limited set of shift templates. It covers one synthetic week, assumes fixed service rates, and omits queue carryover and breaks.

## Phase 2 decision agent

The agent rescores the same 120 candidate schedules for each demand forecast, calculates the payroll-service Pareto frontier, applies four business constraints, and ranks the feasible alternatives. The constraints cover wage budget, total paid hours, checkout service, and Drive Up service. Individual availability, training, and scheduling checks carry over from Phase 1. The decision rules support payroll priority, service priority, balanced objectives, or channel service parity. When no schedule qualifies, the agent explains the conflicts and escalates.

| Operating scenario | Selected schedule | Weekly wages | Same-half-hour service | Feasible |
| --- | --- | ---: | ---: | ---: |
| Normal operating week | S072 | $3,512 | 76.8% | 58 |
| Tighter wage budget | S086 | $3,094 | 67.3% | 20 |
| December holiday surge | S058 | $3,936 | 77.9% | 4 |
| Channel service parity | S112 | $3,512 | 76.3% | 15 |

The holiday case starts with 26 unconstrained frontier points. One survives all four constraints. S058 assigns 140 paid hours to checkout and 96 to Drive Up, with $264 left under the $4,200 pilot wage cap. See [the recommendation](FINAL_RECOMMENDATION.txt) and [the one-page executive summary](images/final_recommendation_summary.png). The notebook also includes a fixed-conditions priority comparison and an infeasible-budget test.

### Evidence and assumptions

Target reported 5.0% comparable traffic growth and 9.8% comparable digital sales growth in its Q3 2026 release. Its 2026 holiday fact sheet lists Drive Up and extended hours that vary by location. The model uses a synthetic 8% checkout lift and 15% Drive Up lift within the same 12-hour daily window as Phase 1. The wage and hours caps and service floors are pilot assumptions. [Target Q3 2026 earnings](https://corporate.target.com/press/release/2026/11/target-corporation-reports-third-quarter-earnings) and [Target holiday fact sheet](https://corporate.target.com/press/fact-sheet/2026/11/holiday-shopping-information)

## Run the analysis

Use Python 3.11 or 3.12. Run these commands from the repository directory.

```bash
python -m pip install -r requirements.txt
jupyter lab optimization_engine.ipynb
```

Choose **Restart Kernel and Run All Cells**. The notebook loads the included CSV inputs, rebuilds the 120-row analysis table in `data/schedule_scenarios.csv`, and writes six charts to `images/` plus the executive recommendation text. Edit the four scenario definitions in Part 2.1 and rerun the notebook to test different operating conditions. To recreate the synthetic inputs, run `python generate_data.py` before running the notebook.

| Path | Contents |
| --- | --- |
| `optimization_engine.ipynb` | Both phases with executed validation, scenarios, charts, and business findings |
| `generate_data.py` | Fixed-seed generator for the forecast, staff roster, and schedules |
| `data/` | Input CSVs, scenario metrics, source documentation, and generation brief |
| `decision_agent.py` | Demand rescoring, scenario filters, ranking, and executive explanations |
| `agent_visuals.py` | Phase 2 charts and decision-process diagram |
| `images/` | Six charts covering exploration, frontiers, scenarios, architecture, and recommendation |
| `FINAL_RECOMMENDATION.txt` | Executive action, expected outcomes, alternatives, and risks |
| `requirements.txt` | Python and notebook dependencies |

The pilot should validate the modeled capacity and wait times with store observations before making a permanent staffing change.
