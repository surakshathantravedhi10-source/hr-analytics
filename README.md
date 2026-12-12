# PeoplePulse | HR Analytics

PeoplePulse is an interactive portfolio project about workforce analytics. It uses synthetic monthly data for six departments from January 2024 through December 2025.

![PeoplePulse dashboard showing headcount, hires, attrition, engagement, and department mix](preview.png)

- **Overview** summarizes headcount, hiring, attrition, and engagement.
- **Workforce** compares employee counts, department mix, and net growth.
- **Hiring** tracks new hires, time to fill, and offer acceptance.
- **Retention** measures departures, overall and voluntary attrition, and engagement.

Filter any report by department and select a 3-, 6-, or 12-month period. KPI cards compare the selected period with the immediately preceding period of equal length. Each chart has a data-table view, and the CSV export contains department totals for the current filters. Open **Methodology** in the dashboard footer for metric definitions.

## Run locally

Use Python 3.10 or newer.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.

## AI tooling

OpenAI Codex assisted with the application design, development, and verification. The built-in OpenAI ImageGen tool produced the [hero illustration](static/people-analytics-hero.webp).

> Use case: stylized-concept. Asset: wide decorative hero image for a people analytics dashboard. A small group of five abstract human busts constructed from luminous sea-glass and dark brushed jade, each with a simple spherical head and rounded shoulders, standing among gently ascending rectangular glass bars on a subtle orthographic floor grid. Refined three-quarter studio render with translucent mint edges, subtle dotted data points, elegant editorial tech-product art direction. Cluster the subjects in the middle and right side, with negative space and a deep near-black evergreen fade on the left and all edges to blend into a #0b2928 web hero. Wide horizontal composition, zoomed out enough for a shallow crop, silhouettes and focal detail centered vertically. No letters, labels, numbers, logos, or mockup interface.
