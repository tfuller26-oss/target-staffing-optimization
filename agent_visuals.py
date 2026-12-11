"""Matplotlib figures for the staffing decision agent."""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.ticker import PercentFormatter, StrMethodFormatter

NAVY = "#16263e"
BLUE = "#215dac"
TEAL = "#00796f"
AMBER = "#be6120"
GREY = "#77869a"
PALE = "#edf4fa"
MONEY = StrMethodFormatter("${x:,.0f}")


def _objective_axes(ax):
    ax.set(xlabel="Weekly scheduled wages", ylabel="Guests served in arrival half-hour")
    ax.xaxis.set_major_formatter(MONEY)
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.grid(axis="y")
    ax.set_axisbelow(True)


def feasible_region(decision, case):
    scores = decision["scores"]
    original = scores[scores.pareto].sort_values("payroll")
    removed = original[~original.feasible]
    retained = original[original.feasible]
    recovered = decision["ranked"].loc[lambda t: ~t.pareto]

    fig, ax = plt.subplots(figsize=(9.4, 5.2), layout="constrained")
    ax.set_title("Holiday staffing | Which schedules qualify?", loc="left", pad=12, fontsize=16)
    ax.scatter(scores.payroll, scores.service_rate, c=GREY, alpha=.30, s=17, label="All schedules")
    ax.plot(original.payroll, original.service_rate, c=GREY, alpha=.55, linewidth=1)
    ax.scatter(removed.payroll, removed.service_rate, marker="x", c=AMBER, s=42,
               label="Frontier point excluded")
    ax.scatter(retained.payroll, retained.service_rate, c=TEAL, s=48,
               label=f"Original frontier retained ({len(retained)})")
    if len(recovered):
        ax.scatter(recovered.payroll, recovered.service_rate, c=BLUE, marker="D", s=52,
                   label="Efficient after constraints")
    ax.axvline(case.budget, color=NAVY, linestyle=":", label=f"${case.budget:,.0f} wage cap")
    if not decision["ranked"].empty:
        choice = decision["ranked"].iloc[0]
        ax.annotate(f"Recommend {choice.name}", (choice.payroll, choice.service_rate),
                    xytext=(-115, -30), textcoords="offset points",
                    arrowprops={"arrowstyle": "->", "color": NAVY}, fontsize=9)
    _objective_axes(ax)
    ax.legend(frameon=True, loc="upper left", fontsize=9)
    return fig


def scenario_comparison(decisions):
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 6.8), sharex=True, sharey=True, layout="constrained")
    fig.suptitle("Four operating scenarios lead to four scheduling choices", fontsize=16, fontweight="bold")
    for ax, (title, result) in zip(axes.flat, decisions.items()):
        scores, ranked = result["scores"], result["ranked"]
        frontier = scores[scores.pareto].sort_values("payroll")
        ax.scatter(scores.payroll, scores.service_rate, s=9, color=GREY, alpha=.23)
        ax.plot(frontier.payroll, frontier.service_rate, color=GREY, linewidth=1,
                label="Unconstrained frontier")
        ax.scatter(ranked.payroll, ranked.service_rate, color=TEAL, s=16, label="Feasible frontier")
        choice = ranked.iloc[0]
        ax.scatter(choice.payroll, choice.service_rate, marker="*", s=115, color=AMBER,
                   edgecolor="white", linewidth=.6, zorder=4, label="Agent selection")
        ax.set_title(f"{title} | {choice.name}", loc="left", fontsize=11)
        _objective_axes(ax)
    axes[0, 0].legend(fontsize=8, loc="upper left", frameon=True)
    return fig


def decision_process():
    fig = plt.figure(figsize=(12, 4.15), facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()
    ax.text(.045, .88, "From 120 schedules to an action a store can take",
            transform=ax.transAxes, fontsize=20, fontweight="bold", color=NAVY)
    cards = [
        ("01  OPTIMIZE", "Build the frontier",
         "Rescore half-hour demand\nCompare payroll and service\nIdentify efficient schedules"),
        ("02  FILTER", "Apply the operating limits",
         "Check wages and paid hours\nProtect checkout and Drive Up\nRecompute the feasible frontier"),
        ("03  SELECT", "Recommend a schedule",
         "Rank by the manager’s priority\nShow outcomes and alternatives\nEscalate when no schedule fits"),
    ]
    for i, (label, heading, body) in enumerate(cards):
        x = .045 + i * .312
        box = FancyBboxPatch((x, .22), .276, .52, boxstyle="round,pad=.009,rounding_size=.017",
                             transform=ax.transAxes, facecolor=PALE, edgecolor="#cfdeec")
        ax.add_patch(box)
        ax.text(x + .016, .646, label, transform=ax.transAxes, color=TEAL,
                fontsize=10, fontweight="bold")
        ax.text(x + .016, .555, heading, transform=ax.transAxes, color=NAVY,
                fontsize=14, fontweight="bold")
        ax.text(x + .016, .448, body, transform=ax.transAxes, color=NAVY,
                fontsize=11, va="top", linespacing=1.45)
        if i < 2:
            ax.annotate("", xy=(x + .308, .485), xytext=(x + .281, .485),
                        xycoords=ax.transAxes, arrowprops={"arrowstyle": "->", "color": BLUE, "lw": 1.7})
    ax.text(.045, .105, "Inputs include half-hour forecast arrivals, trained staff, available shifts and scenario limits.",
            transform=ax.transAxes, fontsize=10, color=GREY)
    return fig


def executive_summary(case, decision):
    choice = decision["ranked"].iloc[0]
    baseline = decision["scores"].loc["S001"]
    fig = plt.figure(figsize=(8.5, 10.5), facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()

    def line(x, y, value, size=12, weight="normal", color=NAVY):
        ax.text(x, y, value, transform=ax.transAxes, fontsize=size, fontweight=weight, color=color, parse_math=False)

    line(.065, .953, "TARGET STAFFING PILOT  /  DECEMBER 2026", 11, "bold", TEAL)
    line(.065, .905, f"Pilot schedule {choice.name}", 29, "bold")
    line(.065, .866, "Protect checkout and Drive Up service during holiday demand.", 12)
    kpis = [
        (f"${choice.payroll:,.0f}", "Weekly wages"),
        (f"{choice.service_rate:.1%}", "Same-half-hour service"),
        (f"+{choice.guests_served - baseline.guests_served:,.0f}", "Guests served on time vs. S001"),
    ]
    for i, (value, label) in enumerate(kpis):
        x = .065 + i * .29
        card = FancyBboxPatch((x, .711), .267, .104, transform=ax.transAxes,
                              boxstyle="round,pad=.009,rounding_size=.012",
                              facecolor=PALE, edgecolor="#cfdeec")
        ax.add_patch(card)
        line(x + .015, .761, value, 21, "bold", BLUE)
        line(x + .015, .731, label, 9)
    line(.065, .655, "Coverage by service", 16, "bold")
    line(.065, .618, f"Checkout: {choice.checkout_hours:.0f} paid hours   |   "
         f"Drive Up: {choice.drive_up_hours:.0f} paid hours", 11)
    chart = fig.add_axes([.20, .449, .69, .135])
    rates = [choice.drive_up_rate, choice.checkout_rate]
    chart.barh(["Drive Up", "Checkout"], rates, height=.43, color=[TEAL, BLUE])
    chart.axvline(case.drive_up_floor, c=AMBER, ls="--", lw=1.4, label="74% pilot floor")
    for i, value in enumerate(rates):
        chart.text(value + .015, i, f"{value:.1%}", va="center", fontsize=10, color=NAVY)
    chart.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    chart.set_xlim(0, 1)
    chart.legend(loc="lower left", bbox_to_anchor=(0, -0.48), frameon=False, fontsize=9)
    line(.065, .340, "Why this schedule", 16, "bold")
    line(.065, .303, f"It meets both service floors and uses {choice.paid_hours:.0f} of "
         f"{case.max_paid_hours:.0f} paid hours.", 11)
    line(.065, .274, f"It leaves ${case.budget - choice.payroll:,.0f} available under the "
         f"${case.budget:,.0f} payroll cap.", 11)
    line(.065, .210, "What to monitor", 16, "bold")
    line(.065, .172, "Track arrivals and same-half-hour service daily for each team.", 11)
    line(.065, .143, "If a channel misses its target twice in a row, rerun with observed demand.", 11)
    line(.065, .086, "Source: Target Q3 2026 release and holiday fact sheet. All store inputs are synthetic.", 9, color=GREY)
    return fig
