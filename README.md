# HR Attrition and Workforce Analytics

**Personal practice project on public data.** Not client work and not employment. I built it to practise the questions a Business Analyst answers from HR data: who is leaving, from where, and what the pattern does and does not support.

## Problem

Replacing an employee costs hiring time and lost productivity, so HR teams want the groups where attrition runs above the company baseline and is big enough to act on. The question here: across 1,470 employees at a 16.1% baseline attrition rate, which departments, job roles, tenure bands and pay bands leave at a materially higher rate, and how large are those groups?

## Data

- **Dataset:** IBM HR Analytics Employee Attrition & Performance, 1,470 rows and 35 columns, one row per employee.
- **Source:** Kaggle, `pavansubhasht/ibm-hr-analytics-attrition-dataset`. Copy used: `emp_attrition.csv` in IBM's `employee-attrition-aif360` repository.
- **Licence:** ODbL for the database and DbCL for the contents, as stated in that repository's README.
- **Shape:** a single snapshot. No dates, no exit reasons, no pay history. Three columns were constant and were dropped: EmployeeCount, Over18, StandardHours.

The raw file is not committed here; `python fetch_data.py` downloads it into `data/`.

## Approach

1. Load the raw CSV and check that `EmployeeNumber` is unique (1,470 rows, no duplicates).
2. Turn `Attrition` into a 0/1 flag, then cut two derived fields: years-at-company bands (0-2, 3-5, 6-10, 11+) and monthly income quartiles, ranked on income with ties broken on employee number so pandas and SQL give identical buckets.
3. Aggregate the attrition rate for every group that matters: department, overtime, tenure band, job role, income quartile, and the overtime x tenure cross.
4. Repeat every aggregation in SQL (`queries.sql`, run against a SQLite copy of the same file) and compare the SQL result with the pandas result row by row. The script fails if they disagree; all 6 checks pass.
5. Draw four charts and one interactive dashboard from the same aggregates, so every figure in this file has a single source.

## Findings

- **Baseline: 16.1%.** 237 of 1,470 employees in the file left.
- **Overtime is the strongest single signal in the data.** Employees working overtime leave at 30.5% (127 of 416) against 10.4% for those who do not (110 of 1054), about 2.9 times the rate.
- **New joiners leave most.** Staff with 0-2 years at the company leave at 29.8% (102 of 342), against 8.1% for 11+ years (20 of 246).
- **The two combine.** Overtime plus 0-2 years at the company is 51.0% (53 of 104), against 20.6% for new joiners without overtime (49 of 238).
- **Department spread is real but smaller.** Sales leads at 20.6% (92 of 446); Research & Development is lowest at 13.8% (133 of 961).
- **Job role:** Sales Representative has the highest rate at 39.8% (33 of 83); Research Director the lowest at 2.5% (2 of 80).
- **Pay band:** the lowest income quartile leaves at 29.3% (108 of 368), the highest at 10.4% (38 of 367).

## Limits

- **One snapshot, no dates.** There is no way to tell whether a leaver left last month or three years ago, so nothing here is a trend and nothing is a forecast.
- **One company, 1,470 people.** Small groups move by several points on a handful of exits; Human Resources, for example, has 63 people in the file.
- **Correlation, not cause.** Overtime and attrition travel together, but the data cannot say whether overtime drives people out or whether teams already under strain work more overtime. There are no exit interviews, no performance outcomes and no salary history.
- **Income quartiles are cut on the whole file**, so a filtered view keeps the original quartile edges rather than re-cutting them.
- **This is a well-known teaching dataset.** Treat the numbers as a method exercise, not as evidence about any real employer.

## Files

| File | What it is |
| --- | --- |
| `fetch_data.py` | Downloads the raw CSV into `data/` and prints its SHA-256 |
| `analysis.py` | Cleans the data, computes every figure, draws the charts, builds the dashboard and writes this README |
| `queries.sql` | The eight SQL queries behind the findings, executed and checked by `analysis.py` |
| `charts/01-attrition-by-department.png` ... `04-attrition-by-income-quartile.png` | The four static charts |
| `dashboard.html` | Self-contained interactive dashboard (Chart.js embedded, works offline) |
| `outputs/metrics.json` | Every number in this README, machine-readable |
| `explainer.md` | 150-word spoken walkthrough for an interview |
| `powerbi/` | Clean CSV exports, the Power BI build guide and a page layout sketch |

## Reproduce

```bash
python fetch_data.py
python analysis.py
```

Python 3.10+ with pandas, numpy and matplotlib. `analysis.py` stops with an assertion error if the SQL and pandas numbers disagree.

## Dashboard

`dashboard.html` is one file with no network calls: Chart.js is embedded, and the two filters (department, overtime) recompute every tile and chart in the browser from the same aggregates as `outputs/metrics.json`.

## Power BI (optional, build it yourself)

No `.pbix` ships with this project, because I have no Power BI Desktop here. Instead this repo carries everything needed to build the same dashboard yourself in about 20 minutes on a normal Windows laptop:

- `powerbi/hr_attrition_model.csv` - the clean table the build guide uses: 1,470 rows, 11 columns, one row per employee, `LeftCompany` as Yes/No.
- `powerbi/hr_attrition_dashboard_table.csv` - the pre-aggregated table the HTML dashboard itself is drawn from (dimensions, Employees, Leavers, TotalMonthlyIncome, AttritionRate).
- `powerbi/POWERBI_GUIDE.md` - numbered click-by-click build order, every DAX measure ready to paste, and what each measure does.
- `powerbi/page-layout.png` - the page layout to copy, so the Power BI page matches the HTML dashboard.

Until you build it, nothing on this page or in the portfolio claims a Power BI file exists.
