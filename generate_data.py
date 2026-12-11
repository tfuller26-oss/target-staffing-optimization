"""Generate comparable schedules for one synthetic week at a representative store."""
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent / "data"
ROLES = ("checkout", "drive_up")
CAPACITY = np.array([8, 5])
WEEKLY_BUDGET = 4500
BLOCKS_PER_DAY = 24
SEED = 261211


def generate_demand(rng):
    # Six two-hour periods, with separate demand peaks across the two services.
    checkout = [7, 11, 17, 15, 22, 12]
    drive_up = [3, 4, 6, 9, 7, 4]
    demand = np.tile(np.repeat(np.column_stack((checkout, drive_up)), 4, axis=0), (7, 1))
    demand = np.clip(
        demand + rng.integers(-2, 3, demand.shape), [4, 1], [24, 10]
    )
    demand[120:] = np.floor(demand[120:] * 1.25).astype(int)
    return pd.DataFrame({
        "day": np.repeat(np.arange(7), BLOCKS_PER_DAY),
        "block": np.tile(np.arange(BLOCKS_PER_DAY), 7),
        "checkout_arrivals": demand[:, 0],
        "drive_up_arrivals": demand[:, 1],
    })


def generate_roster(rng):
    qualifications = [(1, 0)] * 4 + [(0, 1)] * 4 + [(1, 1)] * 8
    wages = [16, 17, 18, 19, 16, 17, 18, 19, 16, 17, 17, 18, 18, 19, 20, 21]
    roster = pd.DataFrame(qualifications, columns=ROLES)
    roster.insert(0, "employee", [f"E{i:02}" for i in range(1, 17)])
    roster["hourly_wage"] = wages
    availability = []
    for i, employee in enumerate(roster.employee):
        day_off = (i + 2) % 7
        for day in range(7):
            if day != day_off:
                start, end = [(0, 24), (0, 20), (4, 24)][rng.choice(3, p=[0.76, 0.12, 0.12])]
                availability.append((employee, day, start, end))
    return roster, pd.DataFrame(availability, columns=["employee", "day", "start", "end"])


def make_schedule(rng, extras, demand, roster, availability, service_bias, noise):
    """Cover both services first, then place optional shifts by unmet demand."""
    coverage = np.zeros((7, BLOCKS_PER_DAY, 2), dtype=int)
    hours = np.zeros(len(roster), dtype=int)
    busy = set()
    shifts = []
    cost = 0
    wages = roster.hourly_wage.to_numpy()
    qualified = roster[list(ROLES)].to_numpy()

    def assign(day, start, end, role, prefer_low_cost):
        nonlocal cost
        duration = (end - start) // 2
        employees = [
            i for i in range(len(roster))
            if qualified[i, role] and hours[i] + duration <= 40 and (i, day) not in busy
            and availability[i, day, 0] <= start and availability[i, day, 1] >= end
            and cost + duration * wages[i] <= WEEKLY_BUDGET
        ]
        if not employees:
            return False
        if prefer_low_cost:
            i = min(employees, key=lambda j: (wages[j], hours[j], j))
        else:
            i = min(employees, key=lambda j: wages[j] + 0.04 * hours[j] + noise * rng.random())
        cost += duration * wages[i]
        hours[i] += duration
        busy.add((i, day))
        shifts.append((roster.employee.iat[i], day, start, end, ROLES[role]))
        coverage[day, start:end, role] += 1
        return True

    for day in range(7):
        for start in (0, 12):
            for role in range(2):
                if not assign(day, start, start + 12, role, extras == 0):
                    return None

    for _ in range(extras):
        unmet = np.maximum(0, demand - coverage * CAPACITY)
        choices = []
        for day in range(7):
            for start in (0, 4, 8, 12, 16):
                for role in range(2):
                    gain = np.minimum(unmet[day, start:start + 8, role], CAPACITY[role]).sum()
                    if gain:
                        score = gain * service_bias[role] + noise * rng.uniform(0, 10)
                        choices.append((score, day, start, role))
        for _, day, start, role in sorted(choices, reverse=True):
            if assign(day, start, start + 8, role, False):
                break
        else:
            return None

    return shifts


def main():
    rng = np.random.default_rng(SEED)
    demand = generate_demand(rng)
    roster, availability = generate_roster(rng)
    demand_values = demand.filter(like="_arrivals").to_numpy().reshape(7, 24, 2)
    windows = np.full((len(roster), 7, 2), -1)
    employee_index = {employee: i for i, employee in enumerate(roster.employee)}
    for row in availability.itertuples(index=False):
        windows[employee_index[row.employee], row.day] = (row.start, row.end)
    rows = []
    signatures = set()
    for scenario in range(120):
        extras = 0 if scenario == 0 else 1 + (scenario - 1) % 20
        # Bias towards varied service priorities and include off-peak alternatives.
        for _ in range(100):
            bias = rng.choice([0.55, 0.85, 1.0, 1.25, 1.6])
            noise = rng.choice([0.0, 0.5, 1.5, 4.0, 8.0])
            shifts = make_schedule(rng, extras, demand_values, roster, windows, (1.0, bias), noise)
            if shifts is not None and tuple(sorted(shifts)) not in signatures:
                signatures.add(tuple(sorted(shifts)))
                rows.extend((f"S{scenario + 1:03}", *shift) for shift in shifts)
                break
        else:
            raise RuntimeError(f"Could not construct unique feasible schedule {scenario + 1}")
    DATA.mkdir(exist_ok=True)
    demand.to_csv(DATA / "demand.csv", index=False)
    roster.to_csv(DATA / "roster.csv", index=False)
    availability.to_csv(DATA / "availability.csv", index=False)
    pd.DataFrame(rows, columns=["schedule", "employee", "day", "start", "end", "role"]).to_csv(
        DATA / "shifts.csv", index=False
    )


if __name__ == "__main__":
    main()
