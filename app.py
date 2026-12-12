import csv
import io
import math

from flask import Flask, Response, render_template, request, url_for

from report import DEPARTMENTS, EXPORT_COLUMNS, PERIODS, get_report

app = Flask(__name__)

METRICS = {
    "headcount": dict(label="Total headcount", icon="users", tint="green"),
    "hires": dict(label="New hires", icon="user-plus", tint="blue"),
    "attrition": dict(label="Attrition rate", icon="logout", tint="orange", unit="pp", lower=True),
    "engagement": dict(label="Engagement score", icon="heart", tint="purple", unit="pts", suffix="/ 100"),
    "average_headcount": dict(label="Average headcount", icon="users", tint="blue"),
    "net_growth": dict(label="Net workforce growth", icon="activity", tint="green", unit="employees"),
    "time_to_fill": dict(label="Average time to fill", icon="clock", tint="orange", unit="days", suffix="days", lower=True),
    "offer_acceptance": dict(label="Offer acceptance", icon="briefcase", tint="purple", unit="pp"),
    "exits": dict(label="Departures", icon="logout", tint="blue", lower=True),
    "voluntary_attrition": dict(label="Voluntary attrition", icon="logout", tint="orange", unit="pp", lower=True),
}
VIEWS = {
    "overview": dict(
        label="Overview", icon="grid", title="Workforce overview",
        description="Track headcount, hiring, and retention in one place.",
        chart="Headcount trend", caption="Active employees at the end of each month", series="headcount",
        cards=("headcount", "hires", "attrition", "engagement"),
        columns=("headcount", "hires", "exits", "attrition", "engagement"),
    ),
    "workforce": dict(
        label="Workforce", icon="users", title="Workforce composition",
        description="See how headcount and engagement vary across your teams.",
        chart="Net workforce growth", caption="Monthly hires minus departures", series="net_growth",
        cards=("headcount", "average_headcount", "net_growth", "engagement"),
        columns=("headcount", "average_headcount", "net_growth", "engagement"),
    ),
    "hiring": dict(
        label="Hiring", icon="briefcase", title="Hiring performance",
        description="Compare recruiting volume, time to fill, and offer acceptance.",
        chart="Hiring trend", caption="Employees who joined each month", series="hires",
        cards=("hires", "net_growth", "time_to_fill", "offer_acceptance"),
        columns=("hires", "net_growth", "time_to_fill", "offer_acceptance"),
    ),
    "retention": dict(
        label="Retention", icon="heart", title="Retention and engagement",
        description="Explore departures, attrition rates, and survey scores by team.",
        chart="Attrition trend", caption="Monthly departures as a share of average headcount", series="attrition",
        cards=("attrition", "voluntary_attrition", "exits", "engagement"),
        columns=("exits", "attrition", "voluntary_attrition", "engagement"),
    ),
}
DEPARTMENT_NAMES = {"all": "All departments", **{team["id"]: team["name"] for team in DEPARTMENTS}}


def display(metric, value):
    if METRICS[metric].get("unit") == "pp":
        return f"{value:.1f}%"
    return f"{value:,.0f}"


def line_points(values, width, height, low, high):
    return [
        (index * width / (len(values) - 1), height - (value - low) * height / (high - low or 1))
        for index, value in enumerate(values)
    ]


def line_path(points):
    return " ".join(f"{'L' if i else 'M'}{x:.2f},{y:.2f}" for i, (x, y) in enumerate(points))


def metric_card(metric, report):
    info = METRICS[metric]
    value, previous = report["metrics"][metric], report["previous"][metric]
    values = [month[metric] for month in report["trend"]]
    points = line_points(values, 74, 26, min(values), max(values))
    unit = info.get("unit")
    change = value - previous if unit else (100 * (value - previous) / abs(previous) if previous else None)
    precision = 0 if unit in ("days", "employees") else 1
    rounded = round(change, precision) if change is not None else None
    movement = "flat"
    if rounded:
        movement = "positive" if (rounded < 0) == bool(info.get("lower")) else "negative"

    return {
        **info,
        "value": display(metric, value),
        "path": line_path(points),
        "endpoint": points[-1],
        "movement": movement,
        "direction": "down" if (rounded or 0) < 0 else "up",
        "delta": "No baseline" if rounded is None else f"{abs(rounded):.{precision}f}{f' {unit}' if unit else '%'}",
    }


def chart_data(series, trend):
    values = [month[series] for month in trend]
    maximum = max(values)
    minimum = min(values) if series == "headcount" else min(0, *values)
    span = maximum - minimum or max(1, maximum * 0.2)
    target = max(0.1 if series == "attrition" else 1, span / 4)
    magnitude = 10 ** math.floor(math.log10(target))
    step = next(factor * magnitude for factor in (1, 2, 2.5, 5, 10) if factor * magnitude >= target)
    lower = minimum - span * 0.09 if series == "headcount" else minimum
    low = math.floor(lower / step) * step
    high = math.ceil((maximum + span * 0.07) / step) * step
    intervals = round((high - low) / step)
    width, height = 700, 190
    ticks = [
        {"label": display(series, high - i * step), "y": i * height / intervals}
        for i in range(intervals + 1)
    ]
    coordinates = line_points(values, width, height, low, high)
    points = [
        {
            "left": x * 100 / width,
            "top": y * 100 / height,
            "month": row["date"].strftime("%b"),
            "date": row["date"].strftime("%B %Y"),
            "value": display(series, row[series]),
        }
        for (x, y), row in zip(coordinates, trend)
    ]
    return {"width": width, "height": height, "path": line_path(coordinates), "ticks": ticks, "points": points}


def department_mix(report):
    total = report["metrics"]["headcount"]
    departments = sorted(report["teams"], key=lambda team: team["headcount"], reverse=True)
    angle = 0
    stops = []
    for team in departments:
        share = 100 * team["headcount"] / total
        stops.append(f"{team['color']} {angle:.5f}% {angle + share:.5f}%")
        angle += share
        team["share"] = round(share)
    return departments, ", ".join(stops)


def checked_arg(name, options, default):
    value = request.args.get(name, default)
    return value if value in options else default


@app.get("/")
def dashboard():
    view_id = checked_arg("view", VIEWS, "overview")
    department = checked_arg("department", DEPARTMENT_NAMES, "all")
    period = checked_arg("period", PERIODS, "year")
    view = VIEWS[view_id]
    sort = checked_arg("sort", (*view["columns"], "name"), view["columns"][0])
    order = checked_arg("order", ("asc", "desc"), "desc")
    show_data = request.args.get("data") == "1"
    report = get_report(department, period)
    mix, stops = department_mix(report)
    range_label = f"{report['start']:%b} – {report['end']:%b %Y}"

    def report_url(**changes):
        filters = dict(view=view_id, department=department, period=period, sort=sort, order=order)
        if show_data:
            filters["data"] = "1"
        return url_for("dashboard", **(filters | changes))

    return render_template(
        "dashboard.html", views=VIEWS, current_view=view_id, view=view, metrics=METRICS,
        department_names=DEPARTMENT_NAMES, department=department, period=period, periods=PERIODS,
        range_label=range_label, report=report, cards=[metric_card(key, report) for key in view["cards"]],
        chart=chart_data(view["series"], report["trend"]), show_data=show_data,
        mix=mix, stops=stops, total=display("headcount", report["metrics"]["headcount"]),
        teams=sorted(report["teams"], key=lambda team: team[sort], reverse=order == "desc"),
        sort=sort, order=order, report_url=report_url, display=display,
    )


@app.get("/report.csv")
def export_csv():
    department = checked_arg("department", DEPARTMENT_NAMES, "all")
    period = checked_arg("period", PERIODS, "year")
    report = get_report(department, period)
    output = io.StringIO()
    writer = csv.writer(output)
    start, end = f"{report['start']:%Y-%m}", f"{report['end']:%Y-%m}"
    writer.writerow(["Reporting period start", "Reporting period end", "Data source", *EXPORT_COLUMNS.values()])
    for team in report["teams"]:
        values = [round(team[key], 2) if isinstance(team[key], float) else team[key] for key in EXPORT_COLUMNS]
        writer.writerow([start, end, "Synthetic demo data", *values])

    return Response(
        output.getvalue(), mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="peoplepulse-{start}-to-{end}.csv"'},
    )


if __name__ == "__main__":
    app.run(port=8000)
