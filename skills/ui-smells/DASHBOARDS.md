# Dashboards: Lakeview and chart layouts

A dashboard's job is to answer a known set of questions at a glance. Smells here mostly sit in titles, text widgets and KPI tiles. Run the script on `.lvdash.json` files, or on the source of a custom dashboard (the web rules in [WEB.md](WEB.md) then apply too).

## 2 Leakage

Shows as titles that name the table, the query or the method (`Daily rollup from fact_orders (SQL warehouse)`), and text widgets explaining how the dashboard was built.

Fix: title each widget with the question it answers or the measure plus its unit (`Orders per day`, `Revenue (EUR, last 30 days)`). Put data lineage in the dashboard description, not on the canvas.

## 3 Fake telemetry (`telemetry`)

Shows as `LIVE` or `Real-time` labels on data refreshed daily, and green "healthy" indicators that never change colour.

Fix: show the data's actual freshness once (`Data as of 6 Dec, 06:00`). Use colour only for a threshold someone acts on.

## 5 Card inception (`card-grid`)

Shows as a row of six or more identical KPI tiles with no ranking, or KPI tiles that repeat what the chart below already shows.

Fix: keep the two or three numbers someone acts on, ranked by importance, each with its comparison (vs last period, vs target). Give the main chart the most space.

## 6 Emoji and 7 Performative copy (`emoji`, `hype`, `not-just`)

Shows as `🚀 Growth Overview`, `✨ Insights`, `Unlock your sales potential`.

Fix: write plain nouns: `Growth`, `Sales by region`. Text widgets state findings (`EMEA fell 8% after the price change`), not invitations.

## 4 Colour

Shows as a rainbow categorical palette on a single measure, or a purple theme.

Fix: one colour for one measure, a muted grey for context, and the accent only for the series being discussed. When the `dataviz` skill is available, follow its palette rules.

## Review-only checks

- Every number has a unit and a time window.
- Every chart's title can be answered by looking at that chart.
