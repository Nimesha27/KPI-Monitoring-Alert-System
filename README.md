# KPI Monitoring & Alert System

An end-to-end business intelligence and anomaly monitoring project that combines **Power BI, DAX, Python and Streamlit** to track financial performance, engagement, investor acquisition and token sales.

The system compares daily KPI values with seven-day rolling baselines, detects significant deviations, classifies alert severity and presents actionable exception reports through two complementary interfaces.

## Project objectives

- Monitor four business KPIs through interactive dashboards.
- Establish a rolling reference point for normal performance.
- Identify unusually large increases and decreases using transparent, rule-based detection.
- Prioritise exceptions by severity and generate readable alert messages.
- Validate that the Python and Power BI implementations produce consistent results.

## Dashboard previews

### 1. Executive Overview

Latest KPI values, historical performance trends and interactive date filtering.

![Executive Overview](screenshots/executive_overview.png)

### 2. KPI Performance Monitoring

Actual daily values compared with seven-day rolling baselines, percentage deviations and dynamic anomaly indicators.

![KPI Performance Monitoring](screenshots/kpi_performance_monitoring.png)

### 3. Anomaly & Alert Centre

Anomaly counts, KPI and severity breakdowns, and a filterable alert history containing actual values, baselines, percentage deviations and generated alert messages.

![Anomaly & Alert Centre](screenshots/anomaly_alert_centre.png)

## Technology stack

| Technology | Purpose |
| --- | --- |
| Power BI Desktop | Interactive business intelligence reporting |
| Power Query | Data import, data type validation and preparation |
| DAX | Calculated columns, measures, rolling baselines, status logic and conditional formatting |
| Python | Data validation, transformation and anomaly detection |
| pandas | Time-series calculations and KPI history |
| Streamlit | Interactive Python monitoring application |
| Plotly | Time-series visualisations and anomaly summaries |
| Excel / openpyxl | Source dataset and ingestion |

## Dataset

The workbook contains 42 consecutive daily observations from **1 December 2025 to 11 January 2026**. Four KPIs are evaluated for each day, producing 168 KPI-level observations.

| Column | Description |
| --- | --- |
| Date | Observation date |
| Daily_revenue_GBP | Daily revenue in GBP |
| Daily_active_users | Daily active user count |
| New_investors | Daily new investor count |
| tokens_sold | Daily token sales volume |

The application validates required fields, numeric values, unique dates and consecutive observations before calculating the baselines.

## Methodology

1. Import, validate and sort daily observations by date.
2. Calculate a seven-day rolling average for each KPI, including the current day and previous six days.
3. Calculate the percentage deviation from the rolling baseline.
4. Flag an anomaly when the absolute deviation is at least 20%.
5. Assign severity and direction, and generate a descriptive alert message.
6. Display the results in Power BI and Streamlit with interactive filtering.

**Deviation (%) = (Actual − Rolling Baseline) / Rolling Baseline × 100**

The first six observations per KPI are marked as insufficient data, as are cases where the baseline is zero. The baseline is calculated before applying a reporting-period filter, preserving the available historical context.

| Absolute deviation | Severity | Anomaly flag |
| --- | --- | --- |
| Below 10% | Low | No |
| 10% to below 20% | Moderate | No |
| 20% to below 30% | High | Yes |
| 30% or greater | Critical | Yes |
| Insufficient baseline | Insufficient Data | Not evaluated |

The severity bands are project-defined thresholds, not industry-standard risk ratings.

### Architecture

```mermaid
flowchart TD
    A[Excel KPI dataset] --> B[Data validation and preparation]
    B --> C[Power BI and DAX]
    B --> D[Python and pandas]
    C --> E[Rolling baselines and deviations]
    D --> F[Rolling baselines and deviations]
    E --> G[Anomaly severity and alert history]
    F --> H[Anomaly severity and alert history]
    G --> I[Power BI report]
    H --> J[Streamlit application]
```

## Results and validation

The Python calculation layer was checked against the dataset and the Power BI report's expected totals.

| Metric | Result |
| --- | ---: |
| Daily observations | 42 |
| KPI-level observations | 168 |
| Evaluated KPI observations | 144 |
| Normal observations | 126 |
| Anomalies | 18 |
| Negative anomalies | 17 |
| Positive anomalies | 1 |
| Critical anomalies | 6 |
| High-severity anomalies | 12 |
| Insufficient baseline observations | 24 |

### Anomalies by KPI

| KPI | Anomalies |
| --- | ---: |
| Revenue | 0 |
| Active Users | 5 |
| New Investors | 7 |
| Tokens Sold | 6 |

### Latest recorded day — 11 January 2026

| KPI | Actual | 7-day baseline | Deviation | Status |
| --- | ---: | ---: | ---: | --- |
| Revenue | £4,300 | £4,900 | −12.24% | Normal |
| Active Users | 145 | 180 | −19.44% | Normal |
| New Investors | 8 | 12.57 | −36.36% | Critical |
| Tokens Sold | 125 | 160.71 | −22.22% | High |

### Business insights

- New investor acquisition recorded the highest anomaly count (7), including six critical declines.
- Active users and token sales also declined materially during early January.
- On the latest recorded day, investor acquisition and token sales exceeded the anomaly threshold.
- These observations can help prioritise further investigation; they do not establish the causes of the changes.

## Repository structure

```text
KPI-Monitoring-Alert-System/
├── data/
│   └── Book.xlsx
├── powerbi/
│   └── KPI_Monitoring_Dashboard.pbix
├── screenshots/
│   ├── executive_overview.png
│   ├── kpi_performance_monitoring.png
│   └── anomaly_alert_centre.png
├── app.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Run the Streamlit application

Python 3.11 is recommended.

Clone or download this repository, open a terminal in its root directory, and make sure the authorised dataset is located at `data/Book.xlsx`.

On Windows:

```cmd
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

On macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open http://localhost:8501 if the browser does not open automatically.

The Streamlit application provides the same four KPI calculations, comparisons and exception alerts, along with selectable dates, KPI and severity filters, and CSV export of filtered alerts.

## Open the Power BI report

1. Download and open `powerbi/KPI_Monitoring_Dashboard.pbix` in Power BI Desktop.
2. Explore the three report pages using the slicers and interactive charts.
3. To refresh the dataset on a different computer, select **Transform data → Data source settings → Change Source** and point to your authorised local copy of `data/Book.xlsx`.
4. Apply changes and refresh the report.

## Limitations and future improvements

- This is a historical-data monitoring prototype, not a live ingestion or notification platform.
- The current day's value contributes to the rolling baseline, so extreme observations can influence their own reference point. A previous-days-only baseline would be a useful future comparison.
- The fixed 20% threshold is transparent and reproducible, but is not a statistically calibrated forecast or a machine-learning anomaly detector.
- The dataset is small; seasonal patterns and business causes cannot be established reliably from it.
- Future extensions could include configurable thresholds, seasonality-aware detection, database ingestion, scheduled refresh, and email or messaging notifications.

## Author

**Sanduni Nimesha Gunasekara**

MSc Big Data Analytics | Data Analytics · Business Intelligence · Python

