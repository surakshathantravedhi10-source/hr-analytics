from collections import defaultdict
from datetime import date
from math import floor

DEPARTMENTS = [
    dict(id="engineering", name="Engineering", color="#136a54", tint="#e8f4ee", opening=296, recruiting=8, turnover=3, engagement=86, time_to_fill=39),
    dict(id="operations", name="Operations", color="#42a385", tint="#e6f5ee", opening=207, recruiting=6, turnover=3, engagement=80, time_to_fill=29),
    dict(id="sales", name="Sales", color="#8d79c6", tint="#f0ecfa", opening=153, recruiting=5, turnover=3, engagement=78, time_to_fill=32),
    dict(id="marketing", name="Marketing", color="#eeb770", tint="#fdf3e4", opening=116, recruiting=4, turnover=2, engagement=85, time_to_fill=26),
    dict(id="people", name="People & HR", color="#77b8ca", tint="#e7f4f8", opening=73, recruiting=3, turnover=1, engagement=88, time_to_fill=25),
    dict(id="finance", name="Finance", color="#a7ca91", tint="#edf5e7", opening=61, recruiting=2, turnover=1, engagement=83, time_to_fill=34),
]
PERIODS = {"year": 12, "half": 6, "quarter": 3}
EXPORT_COLUMNS = {
    "name": "Department",
    "opening": "Opening headcount",
    "headcount": "Closing headcount",
    "average_headcount": "Average headcount",
    "hires": "New hires",
    "exits": "Departures",
    "net_growth": "Net growth",
    "attrition": "Attrition (%)",
    "voluntary_attrition": "Voluntary attrition (%)",
    "engagement": "Engagement score (out of 100)",
    "time_to_fill": "Average time to fill (days)",
    "offer_acceptance": "Offer acceptance (%)",
}

HIRING_SEASON = [-1, -2, 0, 2, 0, 2, -3, 0, 2, 1, 0, -2]
EXIT_SEASON = [0, 0, 1, 0, 0, 1, 0, 1, 0, 0, 1, 0]


def vary(seed, radius):
    return (seed * 97 + seed * seed * 31) % (2 * radius + 1) - radius


def build_history():
    for team_index, team in enumerate(DEPARTMENTS):
        closing = team["opening"]
        for index in range(24):
            year, month = divmod(index, 12)
            seed = index * 13 + team_index * 21 + 5
            opening = closing
            hires = max(1, team["recruiting"] + HIRING_SEASON[month] + vary(seed, 2) + year)
            exits = max(0, team["turnover"] + EXIT_SEASON[month] + vary(seed + 3, 1) - (year and team_index % 2 == 0))
            responses = floor(opening * (0.64 + (seed % 11) / 100) + 0.5)
            engagement = team["engagement"] + vary(seed + 5, 3) + year * 3
            time_to_fill = team["time_to_fill"] + vary(seed + 8, 5) - year * 3
            closing = opening + hires - exits
            yield {
                "department": team["id"],
                "date": date(2024 + year, month + 1, 1),
                "opening": opening,
                "closing": closing,
                "hires": hires,
                "exits": exits,
                "voluntary": max(0, exits - (seed % 4 == 0 or exits >= 4)),
                "offers": hires + (seed % 3 == 0) + (seed % 7 == 0),
                "responses": responses,
                "engagement_points": engagement * responses,
                "time_to_fill_days": time_to_fill * hires,
            }


HISTORY = tuple(build_history())


def summarize(records):
    first, last = records[0]["date"], records[-1]["date"]
    months = len({row["date"] for row in records})

    def total(key):
        return sum(row[key] for row in records)

    opening = sum(row["opening"] for row in records if row["date"] == first)
    headcount = sum(row["closing"] for row in records if row["date"] == last)
    average = (total("opening") + total("closing")) / (2 * months)
    hires, exits = total("hires"), total("exits")

    return {
        "opening": opening,
        "headcount": headcount,
        "average_headcount": average,
        "hires": hires,
        "exits": exits,
        "net_growth": hires - exits,
        "attrition": 100 * exits / average,
        "voluntary_attrition": 100 * total("voluntary") / average,
        "engagement": total("engagement_points") / total("responses"),
        "time_to_fill": total("time_to_fill_days") / hires,
        "offer_acceptance": 100 * hires / total("offers"),
    }


def get_report(department_id, period):
    months = PERIODS[period]
    start = date(2025, 13 - months, 1)
    end = date(2025, 12, 1)
    prior_start = date(2024, 1, 1) if months == 12 else date(2025, 13 - 2 * months, 1)
    teams = [team for team in DEPARTMENTS if department_id in ("all", team["id"])]
    team_ids = {team["id"] for team in teams}
    by_month = defaultdict(list)
    by_team = defaultdict(list)
    current, prior = [], []

    for row in HISTORY:
        if row["department"] not in team_ids:
            continue
        if start <= row["date"] <= end:
            current.append(row)
            by_month[row["date"]].append(row)
            by_team[row["department"]].append(row)
        elif prior_start <= row["date"] < start:
            prior.append(row)

    return {
        "start": start,
        "end": end,
        "months": months,
        "metrics": summarize(current),
        "previous": summarize(prior),
        "trend": [{"date": month, **summarize(rows)} for month, rows in sorted(by_month.items())],
        "teams": [{**team, **summarize(by_team[team["id"]])} for team in teams],
    }
