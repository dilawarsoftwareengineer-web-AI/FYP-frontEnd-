"""Chart data from stored financial records (FR-10.x). No synthetic points are added."""
from __future__ import annotations

import io

CHART_TYPES = ("revenue", "profit", "burn", "growth", "customers")


def _f(v):
    return None if v is None else float(v)


def chart_data(records, chart_type: str) -> dict:
    recs = sorted(records, key=lambda r: r.year)
    if chart_type == "revenue":
        series = [{"name": "Revenue (PKR)", "points": [{"x": r.year, "y": _f(r.revenue)} for r in recs]}]
    elif chart_type == "profit":
        series = [{"name": "Profit margin (%)", "points": [{"x": r.year, "y": _f(r.profit_margin)} for r in recs]},
                  {"name": "Estimated profit (PKR)", "points": [
                      {"x": r.year, "y": None if r.profit_margin is None else round(_f(r.revenue) * _f(r.profit_margin) / 100, 2)} for r in recs]}]
    elif chart_type == "burn":
        series = [{"name": "Monthly expenses (PKR)", "points": [{"x": r.year, "y": _f(r.monthly_expenses)} for r in recs]},
                  {"name": "Cash balance (PKR)", "points": [{"x": r.year, "y": _f(r.cash_balance)} for r in recs]},
                  {"name": "Runway (months)", "points": [
                      {"x": r.year, "y": None if not r.monthly_expenses or r.cash_balance is None else round(_f(r.cash_balance) / _f(r.monthly_expenses), 1)}
                      for r in recs]}]
    elif chart_type == "growth":
        series = [{"name": "Revenue growth (%)", "points": [{"x": r.year, "y": _f(r.growth_rate)} for r in recs]}]
    elif chart_type == "customers":
        series = [{"name": "Customers", "points": [{"x": r.year, "y": _f(r.customers)} for r in recs]}]
    else:
        raise ValueError(chart_type)
    return {"type": chart_type, "series": series, "empty": not recs}


def chart_png(data: dict) -> bytes:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter, MaxNLocator

    fig, ax = plt.subplots(figsize=(7, 3.5), dpi=110)
    lines, months_axis = [], None
    for i, s in enumerate(data["series"]):
        pts = [(p["x"], p["y"]) for p in s["points"] if p["y"] is not None]
        if not pts:
            continue
        target = ax
        if "(months)" in s["name"]:   # months on the rupee axis would draw the runway as a flat line at zero
            target = months_axis = months_axis or ax.twinx()
            target.set_ylabel("Months")
            target.set_ylim(0, max(y for _, y in pts) * 1.25 or 1)
        lines += target.plot([p[0] for p in pts], [p[1] for p in pts], marker="o", label=s["name"], color=f"C{i}",
                             linestyle="--" if target is not ax else "-")
    ax.set_title(data["type"].title())
    ax.grid(alpha=0.3)
    years = sorted({p["x"] for s in data["series"] for p in s["points"]})
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))   # years, never 2023.25
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}"))
    if len(years) == 1:
        ax.set_xlim(years[0] - 1, years[0] + 1)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.2f}".rstrip("0").rstrip(".")))
    if lines:
        ax.legend(handles=lines, fontsize=8)
    buf = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buf, format="png")
    plt.close(fig)
    return buf.getvalue()
