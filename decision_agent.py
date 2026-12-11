"""Rescore candidate staffing schedules and enforce scenario requirements."""
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from generate_data import CAPACITY, ROLES

PRIORITIES = ("payroll", "service", "balanced", "equity")
RULES = {
    "payroll": "Choose the lowest wages that satisfy both readiness targets.",
    "service": "Serve the most same-block guests within the staffing limits.",
    "balanced": "Give payroll and combined service equal weight on a common scale.",
    "equity": "Minimize the service-rate gap between checkout and Drive Up.",
}
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


@dataclass(frozen=True)
class Scenario:
    """One modeled operating week and its management requirements."""

    name: str
    budget: float
    checkout_floor: float
    drive_up_floor: float
    priority: str = "balanced"
    checkout_demand: float = 1.0
    drive_up_demand: float = 1.0
    max_paid_hours: float = 248

    def __post_init__(self):
        factors = (self.checkout_demand, self.drive_up_demand)
        limits = (self.budget, self.max_paid_hours)
        floors = (self.checkout_floor, self.drive_up_floor)
        if (not np.isfinite((*limits, *factors, *floors)).all()
                or min(factors) <= 0 or min(limits) < 0 or min(floors) < 0 or max(floors) > 1):
            raise ValueError("Use positive demand factors, nonnegative limits and service floors from 0 to 1.")
        if self.priority not in PRIORITIES:
            raise ValueError(f"Unknown priority {self.priority!r}. Choose from {PRIORITIES}.")


def pareto_mask(scores):
    """An efficient row has no equal-or-cheaper peer serving as many guests with one strict gain."""
    cost = scores.payroll.to_numpy()
    served = scores.guests_served.to_numpy()
    no_worse = (cost[:, None] <= cost) & (served[:, None] >= served)
    improved = (cost[:, None] < cost) | (served[:, None] > served)
    return ~np.any(no_worse & improved, axis=0)


def constraint_violations(scores, scenario):
    """Report each failed requirement separately so exclusions are traceable."""
    return pd.DataFrame({
        "Payroll cap": scores.payroll.gt(scenario.budget),
        "Checkout service floor": scores.checkout_rate.lt(scenario.checkout_floor),
        "Drive Up service floor": scores.drive_up_rate.lt(scenario.drive_up_floor),
        "Paid hours cap": scores.paid_hours.gt(scenario.max_paid_hours),
    }, index=scores.index)


class DecisionAgent:
    """Rank the Pareto-efficient schedules that satisfy the operating rules."""

    def __init__(self, scenarios, staffed, arrivals):
        self.base = scenarios[["payroll", "checkout_hours", "drive_up_hours"]].copy()
        self.base["paid_hours"] = self.base.checkout_hours + self.base.drive_up_hours
        self.arrivals = np.asarray(arrivals)
        self.shifts = staffed.copy()
        self.capacity = np.zeros((len(self.base), *self.arrivals.shape), dtype=int)
        for i, schedule in enumerate(self.base.index):
            for row in self.shifts[self.shifts.schedule.eq(schedule)].itertuples(index=False):
                role = ROLES.index(row.role)
                self.capacity[i, row.day, row.start:row.end, role] += CAPACITY[role]

    def evaluate(self, scenario):
        """Apply the demand factors to each half hour, then cap service at capacity."""
        factors = [scenario.checkout_demand, scenario.drive_up_demand]
        arrivals = np.rint(self.arrivals * factors).astype(int)
        totals = arrivals.sum(axis=(0, 1))
        if (totals <= 0).any():
            raise ValueError("Each service must have positive demand after rounding.")
        served = np.minimum(self.capacity, arrivals).sum(axis=(1, 2))
        scores = self.base.copy()
        scores["guests_served"] = served.sum(axis=1)
        scores["forecast_arrivals"] = totals.sum()
        scores["service_rate"] = served.sum(axis=1) / totals.sum()
        scores["checkout_rate"] = served[:, 0] / totals[0]
        scores["drive_up_rate"] = served[:, 1] / totals[1]
        return scores

    def recommend(self, scenario):
        scores = self.evaluate(scenario)
        scores["pareto"] = pareto_mask(scores)
        violations = constraint_violations(scores, scenario)
        scores["feasible"] = ~violations.any(axis=1)
        # Channel floors can eliminate a dominant alternative, so recompute
        # efficiency among all feasible schedules after auditing the raw frontier.
        feasible = scores.loc[scores.feasible]
        ranked = self.rank(feasible.loc[pareto_mask(feasible)], scenario.priority)
        return {"scores": scores, "violations": violations, "ranked": ranked}

    @staticmethod
    def rank(eligible, priority):
        """Apply one of four transparent policies and deterministic tie-breaks."""
        options = eligible.reset_index().copy()
        options["channel_gap"] = (options.checkout_rate - options.drive_up_rate).abs()
        for field in ("payroll", "service_rate"):
            spread = options[field].max() - options[field].min()
            options[f"{field}_score"] = (options[field] - options[field].min()) / spread if spread > 0 else 0.0

        options["balance"] = (1 - options.payroll_score + options.service_rate_score) / 2
        columns, ascending = {
            "payroll": (["payroll", "service_rate", "channel_gap"], [True, False, True]),
            "service": (["service_rate", "payroll", "channel_gap"], [False, True, True]),
            "balanced": (["balance", "channel_gap", "payroll"], [False, True, True]),
            "equity": (["channel_gap", "service_rate", "payroll"], [True, False, True]),
        }[priority]
        return options.sort_values([*columns, "schedule"], ascending=[*ascending, True]).set_index("schedule")

    def what_if(self, scenario):
        """Hold demand and limits fixed while changing the decision rule."""
        results = []
        for rule in PRIORITIES:
            ranked = self.recommend(replace(scenario, priority=rule))["ranked"]
            if ranked.empty:
                results.append({"priority": rule, "schedule": "No feasible schedule"})
                continue
            choice = ranked.iloc[0]
            results.append({"priority": rule, "schedule": choice.name, "payroll": choice.payroll,
                            "service_rate": choice.service_rate, "channel_gap": choice.channel_gap})
        return pd.DataFrame(results)

    def explain(self, scenario, decision):
        """Format the chosen staffing action, expected outcomes and implementation risks."""
        ranked, scores = decision["ranked"], decision["scores"]
        if ranked.empty:
            failed = decision["violations"].sum()
            diagnostics = ", ".join(f"{rule}: {count}" for rule, count in failed.items())
            return (f"{scenario.name}\n\nNo feasible schedule. Escalate the resource or service conflict. "
                    f"Failed requirement counts may overlap. {diagnostics}.")
        chosen = ranked.iloc[0]
        cheapest = ranked.sort_values(["payroll", "service_rate"], ascending=[True, False]).iloc[0]
        rapid = ranked.sort_values(["service_rate", "payroll"], ascending=[False, True]).iloc[0]
        feasible = scores.loc[scores.feasible]
        best_pickup = feasible.sort_values(["drive_up_rate", "payroll"], ascending=[False, True]).iloc[0]
        if cheapest.name == rapid.name:
            alternatives = (
                f"{chosen.name} has both the lowest wages and the highest combined service "
                f"among the feasible options. {best_pickup.name} has the strongest Drive Up "
                f"result ({best_pickup.drive_up_rate:.1%}) at ${best_pickup.payroll:,.0f} "
                f"and {best_pickup.service_rate:.1%} combined service."
            )
        else:
            alternatives = (
                f"The lowest-cost choice is {cheapest.name} at ${cheapest.payroll:,.0f} "
                f"and {cheapest.service_rate:.1%} combined service. The highest-service choice "
                f"is {rapid.name} at ${rapid.payroll:,.0f} and {rapid.service_rate:.1%} combined service."
            )
        current = scores.loc["S001"]
        optional = self.shifts[(self.shifts.schedule == chosen.name) & (self.shifts.paid_hours == 4)]
        additions = optional.groupby("role").paid_hours.sum().reindex(ROLES, fill_value=0)
        busiest = optional.groupby("day").paid_hours.sum().nlargest(3)
        days = ", ".join(f"{DAYS[day]} ({hours:.0f}h)" for day, hours in busiest.items()) or "none"
        return f"""{scenario.name}

Recommended action
Pilot {chosen.name} for the modeled week. Schedule {chosen.checkout_hours:.0f} checkout hours and {chosen.drive_up_hours:.0f} Drive Up hours. This includes {additions.checkout:.0f} supplemental checkout hours and {additions.drive_up:.0f} supplemental Drive Up hours. The largest supplemental allocations are {days}. Use the shift rows for {chosen.name} in data/shifts.csv to brief the scheduling lead.

Expected outcomes
Spend ${chosen.payroll:,.0f} on scheduled wages with ${scenario.budget - chosen.payroll:,.0f} in headroom. Serve {chosen.guests_served:,.0f} of {chosen.forecast_arrivals:,.0f} forecast arrivals in their arrival half-hour ({chosen.service_rate:.1%}), including {chosen.checkout_rate:.1%} at checkout and {chosen.drive_up_rate:.1%} at Drive Up. Versus the minimum-coverage schedule S001 under the same demand, spend ${chosen.payroll - current.payroll:,.0f} more and serve {chosen.guests_served - current.guests_served:,.0f} additional guests in their arrival half-hour.

Reasoning
{RULES[scenario.priority]} The plan uses {chosen.paid_hours:.0f} of {scenario.max_paid_hours:.0f} available paid hours and clears the {scenario.checkout_floor:.0%} checkout and {scenario.drive_up_floor:.0%} Drive Up floors. The agent considered {int(scores.feasible.sum())} feasible schedules and found {len(ranked)} on the feasible frontier.

Alternatives and trade-offs
{alternatives}

Risks and follow-up
The demand, rate targets, and budget are pilot assumptions. Monitor arrival counts, service rates by channel, paid hours and queue spillover daily. If either channel drops below its target on two consecutive days, review actual arrival timing and rerun the model before moving coverage. Confirm local hours, breaks and staffing availability before publishing the shift plan.
"""
