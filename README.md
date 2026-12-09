# HR Attrition and Workforce Analytics

Personal practice project on public data. Not client work, not employment.

I wanted to answer a question a business analyst actually gets asked: who is leaving, from where, and is the pattern big enough to act on? The IBM HR attrition file is a decent place to practise that. It's small enough to hold in your head, and awkward in the usual ways: no dates, no exit reasons.

## The file

1,470 employees, 35 columns, one row each. Kaggle lists it as `pavansubhasht/ibm-hr-analytics-attrition-dataset`; I used the copy in IBM's `employee-attrition-aif360` repository (`emp_attrition.csv`), which states ODbL for the database and DbCL for the contents. Three columns were constant, so I dropped them: EmployeeCount, Over18, StandardHours. Nothing else went.

It's a snapshot, and that shapes everything below. `python fetch_data.py` pulls the raw file into `data/`; the CSV itself isn't committed.

## What I did

Loaded it, checked `EmployeeNumber` is unique (1,470 rows, no duplicates), turned `Attrition` into a 0/1 flag. Then cut two derived fields: years-at-company bands (0-2, 3-5, 6-10, 11+) and monthly income quartiles, ranked on income with ties broken on employee number so pandas and SQL land on the same buckets.

After that I aggregated the attrition rate for department, overtime, tenure band, job role, income quartile, and the overtime x tenure cross. Each aggregation runs twice: once in pandas, once in SQL against a SQLite copy of the same file (`queries.sql`). The script fails if the two disagree. All 6 checks pass.

## What I found

237 of 1,470 people left. Baseline: 16.1%.

Overtime is the strongest single signal in the file. People working it leave at 30.5% (127 of 416); people who don't leave at 10.4% (110 of 1054). About 2.9 times the rate.

New joiners leave most. 0-2 years at the company runs at 29.8% (102 of 342), against 8.1% for 11+ years (20 of 246).

The two stack. Overtime plus 0-2 years is 51.0% (53 of 104). New joiners without overtime sit at 20.6% (49 of 238).

Departments spread less than you'd guess. Sales is highest at 20.6% (92 of 446), Research & Development lowest at 13.8% (133 of 961). Roles separate much more: Sales Representative 39.8% (33 of 83), Research Director 2.5% (2 of 80). By pay band the lowest income quartile leaves at 29.3% (108 of 368) and the highest at 10.4% (38 of 367).

## Files

`analysis.py` cleans the data, computes every figure, draws the four charts, builds the dashboard and writes this README from `outputs/metrics.json`. `queries.sql` holds the eight queries behind the findings. `dashboard.html` is a single file with Chart.js embedded, so it opens with no network; the department and overtime filters recompute every tile and chart in the browser. `explainer.md` is a 150-word walkthrough for an interview.

```bash
python fetch_data.py
python analysis.py
```

Python 3.10+ with pandas, numpy and matplotlib.

## What this can't tell you

No dates, so nothing here is a trend and nothing is a forecast. A leaver in this file could have left last month or three years ago. You can't tell which.

One company, 1,470 people. Small groups swing several points on a handful of exits. Human Resources has 63 people in the file, so its rate is noisy and I wouldn't quote it in a meeting.

Overtime and attrition travel together, and that's where the data stops. It can't say whether overtime pushes people out or whether teams already under strain work more of it. There are no exit interviews, no performance outcomes, no salary history.

Income quartiles are cut on the whole file, so a filtered view keeps the original quartile edges instead of re-cutting them.

It's also a well-known teaching dataset. Treat the numbers as practice with a method, not as evidence about any real employer.
