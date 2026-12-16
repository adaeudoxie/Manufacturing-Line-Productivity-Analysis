# Manufacturing Line Productivity, Downtime and Operational Efficiency Analysis

AnalystLab Africa Experience Lab Internship Programme, Week 8, Data Analytics track.
Author: Favour EuDoxie

Analysis of 38 production batches from a soda bottling line (29 August to 3 September 2024) to measure production efficiency against minimum batch times and identify the causes of downtime.

![Production Overview](dashboards/01%20-%20Production%20Overview.jpg)

## Key findings

- The line ran at 64.0% efficiency: 3,858 actual minutes against a minimum of 2,470 minutes.
- Recorded downtime (1,388 minutes) accounts for all excess production time.
- Five factors cause 80.3% of downtime, led by machine adjustment (23.9%), machine failure (18.3%) and inventory shortage (16.2%).
- Operator-related factors account for 55.9% of downtime.
- CO-2L has the largest excess time per batch (55.4 minutes).

## Tools

Python (pandas) for data validation and preparation; Power BI (Power Query, DAX) for the data model and dashboard.

## Contents

| Path | Description |
|---|---|
| `data/batches.csv` | One row per batch: timings, minimum batch time, excess time, recorded downtime, efficiency and delay flag |
| `data/downtime.csv` | Line downtime in long format: one row per batch and downtime factor |
| `data/products.csv` | Product dimension |
| `data/downtime_factors.csv` | Downtime factor dimension with operator-error flag |
| `scripts/prepare_data.py` | Validates the source workbook and produces the files in `data/` |
| `Manufacturing Line Productivity Analysis.pbix` | Power BI dashboard (7 pages) |
| `dashboards/Full Dashboard.pdf` | PDF export of the seven dashboard pages |
| `dashboards/01 - Production Overview.jpg` to `07 - Batch Detail.jpg` | Image export of each dashboard page |
| `Analytical Report.pdf` | Data preparation, findings, recommendations and limitations |
| `Dashboard Presentation.pptx` | Short presentation explaining the dashboard |

## Reproducing the data

Requires Python 3.10+ with pandas and openpyxl. The source workbook (`Manufacturing_Line_Productivity.xlsx`) was provided by the programme and is not included in this repository.

```
python scripts/prepare_data.py "path/to/Manufacturing_Line_Productivity.xlsx"
```

## Refreshing the dashboard

The Power BI model loads the CSV files in `data/` through the `DataFolder` parameter. After cloning, update the parameter in Power Query (Transform data > Manage parameters) to the local `data` folder path and refresh.

## Key definitions

- Actual minutes: end time minus start time; batches that cross midnight end on the following day.
- Excess minutes: actual minutes minus minimum batch time.
- Production efficiency: total minimum batch minutes / total actual minutes x 100.
- Significant delay: actual minutes at least 1.5 times the minimum batch time.
- Blank downtime cells are treated as no recorded downtime (0 minutes).
