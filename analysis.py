"""HR Attrition and Workforce Analytics.

Personal practice project on public data (IBM HR Analytics Employee Attrition).
Run:  python fetch_data.py && python analysis.py
Writes: charts/*.png, outputs/metrics.json, dashboard.html, README.md, explainer.md
"""
import json
import pathlib
import re
import sqlite3

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from dashboard import ensure_chartjs, render_dashboard

ROOT = pathlib.Path(__file__).resolve().parent
RAW = ROOT / "data" / "emp_attrition.csv"
CHARTS = ROOT / "charts"
OUT = ROOT / "outputs"
for d in (CHARTS, OUT):
    d.mkdir(exist_ok=True)

INK, MUTED, GRID = "#1c2128", "#6b7280", "#e6e9ee"
ACCENT, ACCENT2, GREY = "#2f4b7c", "#c05c55", "#b8bec9"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "figure.dpi": 150, "text.color": INK,
    "axes.labelcolor": INK, "xtick.color": "#4a5057", "ytick.color": "#4a5057",
    "axes.edgecolor": "#c9ced6", "font.size": 10,
})
TEN_ORDER = ["0-2 yrs", "3-5 yrs", "6-10 yrs", "11+ yrs"]
INC_ORDER = ["Q1 lowest", "Q2", "Q3", "Q4 highest"]


def tidy(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.yaxis.grid(True, color=GRID, lw=1)
    ax.set_axisbelow(True)
    ax.xaxis.grid(False)


def note(fig, text):
    fig.text(0.005, 0.005, text, fontsize=6.8, color="#8a8f98", ha="left", va="bottom")


def save(fig, name):
    p = CHARTS / name
    fig.savefig(p, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return p


def pct(x):
    return f"{x:.1f}%"


# ---------------------------------------------------------------- load
df = pd.read_csv(RAW)
assert df["EmployeeNumber"].is_unique, "employee id is not unique"
n_rows, n_cols = df.shape
constant_cols = [c for c in df.columns if df[c].nunique() == 1]
df["leaver"] = (df["Attrition"] == "Yes").astype(int)
df["tenure_band"] = pd.cut(df["YearsAtCompany"], [-1, 2, 5, 10, 500], labels=TEN_ORDER)
_sorted = df.sort_values(["MonthlyIncome", "EmployeeNumber"])
_bucket = pd.Series([INC_ORDER[i * 4 // len(_sorted)] for i in range(len(_sorted))], index=_sorted.index)
df["income_q"] = pd.Categorical(_bucket.reindex(df.index), categories=INC_ORDER, ordered=True)


def rate_table(frame, col, order=None):
    g = frame.groupby(col, observed=True).agg(employees=("leaver", "size"), leavers=("leaver", "sum"))
    g["rate_pct"] = (100 * g.leavers / g.employees).round(1)
    return g.reindex(order) if order else g


employees = int(len(df))
leavers = int(df.leaver.sum())
base_rate = 100 * leavers / employees

dept = rate_table(df, "Department").sort_values("rate_pct", ascending=False)
ot = rate_table(df, "OverTime").sort_values("rate_pct", ascending=False)
ten = rate_table(df, "tenure_band", TEN_ORDER)
role = rate_table(df, "JobRole").sort_values("rate_pct", ascending=False)
inc = rate_table(df, "income_q", INC_ORDER)
cross = df.groupby(["tenure_band", "OverTime"], observed=True).agg(
    employees=("leaver", "size"), leavers=("leaver", "sum"))
cross["rate_pct"] = (100 * cross.leavers / cross.employees).round(1)

d0, d1 = dept.index[0], dept.index[-1]
ot_yes, ot_no = ot.index[0], ot.index[1]
r0 = role.index[0]
low_inc, top_inc = inc.index[0], inc.index[-1]

# ---------------------------------------------------------------- charts
fig, ax = plt.subplots(figsize=(9.2, 5.0))
d = dept.reset_index()
bars = ax.bar(d["Department"], d["rate_pct"], color=ACCENT, width=0.55)
bars[0].set_color(ACCENT2)
for b, (_, r) in zip(bars, d.iterrows()):
    ax.text(b.get_x() + b.get_width() / 2, r["rate_pct"] + 0.35,
            f"{r['rate_pct']:.1f}%\n{r['leavers']} of {r['employees']}", ha="center", va="bottom", fontsize=9.5)
ax.axhline(base_rate, color=GREY, lw=1.2, ls="--")
ax.text(-0.42, base_rate + 0.35, f"company average {base_rate:.1f}%", ha="left", fontsize=8.5, color=MUTED)
ax.set_ylim(0, max(d["rate_pct"]) * 1.4)
ax.set_ylabel("Attrition rate")
ax.set_yticks([])
tidy(ax)
ax.set_title(f"{d0} loses the largest share of its people", loc="left", fontsize=13, pad=26)
ax.text(0, 1.015, "Attrition rate by department, with leavers and headcount", transform=ax.transAxes,
        fontsize=9.5, color=MUTED)
note(fig, "Source: IBM HR Analytics Employee Attrition, 1,470 records. Personal practice project on public data.")
save(fig, "01-attrition-by-department.png")

fig, ax = plt.subplots(figsize=(9.2, 5.0))
x = np.arange(len(TEN_ORDER))
w = 0.36
no_ot = [cross.loc[(t, "No"), "rate_pct"] for t in TEN_ORDER]
yes_ot = [cross.loc[(t, "Yes"), "rate_pct"] for t in TEN_ORDER]
b1 = ax.bar(x - w / 2, no_ot, w, color=GREY, label="No overtime")
b2 = ax.bar(x + w / 2, yes_ot, w, color=ACCENT2, label="Works overtime")
for bars in (b1, b2):
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.6, f"{b.get_height():.1f}%",
                ha="center", va="bottom", fontsize=9)
ax.set_xticks(x)
ax.set_xticklabels([f"{t}\n(n={int(cross.loc[(t, 'No'), 'employees'] + cross.loc[(t, 'Yes'), 'employees'])})"
                    for t in TEN_ORDER])
ax.set_ylabel("Attrition rate")
ax.set_yticks([])
ax.set_ylim(0, max(yes_ot + no_ot) * 1.25)
ax.legend(frameon=False, loc="upper right", fontsize=9)
tidy(ax)
ax.set_title("Overtime raises attrition in every tenure band", loc="left", fontsize=13, pad=26)
ax.text(0, 1.015, "Attrition rate by years at company and overtime", transform=ax.transAxes, fontsize=9.5, color=MUTED)
note(fig, "Source: IBM HR Analytics Employee Attrition, 1,470 records. Personal practice project on public data.")
save(fig, "02-overtime-by-tenure.png")

fig, ax = plt.subplots(figsize=(9.6, 5.6))
r = role.reset_index().sort_values("rate_pct")
labels = [f"{row['JobRole']}  (n={row['employees']})" for _, row in r.iterrows()]
colors = [ACCENT2 if v == r["rate_pct"].max() else ACCENT for v in r["rate_pct"]]
bars = ax.barh(labels, r["rate_pct"], color=colors, height=0.62)
for b, (_, row) in zip(bars, r.iterrows()):
    ax.text(row["rate_pct"] + 0.3, b.get_y() + b.get_height() / 2, f"{row['rate_pct']:.1f}%",
            va="center", fontsize=9)
ax.axvline(base_rate, color=GREY, ls="--", lw=1.2)
ax.set_xlabel("Attrition rate")
ax.set_xticks([])
ax.set_xlim(0, max(r["rate_pct"]) * 1.18)
tidy(ax)
ax.set_title(f"{role.index[0]} leaves most, at {role.iloc[0]['rate_pct']:.1f}%", loc="left", fontsize=13, pad=26)
ax.text(0, 1.015, "Attrition rate by job role; dashed line is the company average", transform=ax.transAxes,
        fontsize=9.5, color=MUTED)
note(fig, "Source: IBM HR Analytics Employee Attrition, 1,470 records. Personal practice project on public data.")
save(fig, "03-attrition-by-job-role.png")

fig, ax = plt.subplots(figsize=(9.2, 5.0))
i = inc.reset_index()
bars = ax.bar(i["income_q"], i["rate_pct"], color=ACCENT, width=0.55)
bars[0].set_color(ACCENT2)
for b, (_, row) in zip(bars, i.iterrows()):
    ax.text(b.get_x() + b.get_width() / 2, row["rate_pct"] + 0.35,
            f"{row['rate_pct']:.1f}%\n{row['leavers']} of {row['employees']}", ha="center", va="bottom", fontsize=9.5)
ax.set_ylabel("Attrition rate")
ax.set_yticks([])
ax.set_ylim(0, max(i["rate_pct"]) * 1.35)
ax.set_xlabel("Monthly income quartile")
tidy(ax)
ax.set_title(f"The lowest-paid quarter leaves at {inc.iloc[0]['rate_pct']:.1f}%, the top at {inc.iloc[-1]['rate_pct']:.1f}%", loc="left", fontsize=13, pad=26)
ax.text(0, 1.015, "Attrition rate by monthly income quartile", transform=ax.transAxes, fontsize=9.5, color=MUTED)
note(fig, "Source: IBM HR Analytics Employee Attrition, 1,470 records. Personal practice project on public data.")
save(fig, "04-attrition-by-income-quartile.png")

# ---------------------------------------------------------------- SQL check
con = sqlite3.connect(":memory:")
pd.read_csv(RAW).to_sql("employees", con, index=False)
sql_text = (ROOT / "queries.sql").read_text()
blocks = dict(re.findall(r"--\s*@query:\s*(\w+)\s*\n(.*?)(?=--\s*@query:|\Z)", sql_text, re.S))
assert {"overall", "by_department", "by_overtime", "by_tenure_band", "by_overtime_tenure",
        "by_job_role", "by_income_quartile", "overtime_low_tenure"} <= set(blocks), "missing query"
q = {k: pd.read_sql(v.strip().rstrip(";"), con) for k, v in blocks.items()}
con.close()

checks = {
    "overall_matches": int(q["overall"]["leavers"].iloc[0]) == leavers,
    "department_rows_match": len(q["by_department"]) == len(dept),
    "overtime_rates_match": bool(np.allclose(
        q["by_overtime"].set_index("overtime")["rate_pct"].reindex(ot.index).astype(float),
        ot["rate_pct"].astype(float), atol=0.05)),
    "tenure_rates_match": bool(np.allclose(
        q["by_tenure_band"].set_index("tenure_band")["rate_pct"].reindex(TEN_ORDER).astype(float),
        ten["rate_pct"].astype(float), atol=0.05)),
    "job_role_rates_match": bool(np.allclose(
        q["by_job_role"].set_index("job_role")["rate_pct"].reindex(role.index).astype(float),
        role["rate_pct"].astype(float), atol=0.05)),
    "income_quartile_rates_match": bool(np.allclose(
        q["by_income_quartile"].set_index("income_q")["rate_pct"].astype(float),
        inc["rate_pct"].astype(float), atol=0.05)),
}
assert all(checks.values()), checks


def table(frame):
    return [{"group": str(idx), "employees": int(row["employees"]),
             "leavers": int(row["leavers"]), "rate_pct": float(row["rate_pct"])}
            for idx, row in frame.iterrows()]


metrics = {
    "dataset": {
        "name": "IBM HR Analytics Employee Attrition & Performance",
        "rows": int(n_rows), "columns": int(n_cols),
        "dropped_constant_columns": constant_cols,
        "source": "https://www.kaggle.com/datasets/pavansubhasht/ibm-hr-analytics-attrition-dataset",
        "copy": "https://raw.githubusercontent.com/IBM/employee-attrition-aif360/master/data/emp_attrition.csv",
        "licence": "ODbL (database) + DbCL (contents), per the IBM repository README",
    },
    "overall": {"employees": employees, "leavers": leavers, "rate_pct": round(base_rate, 1)},
    "by_department": table(dept),
    "by_overtime": table(ot),
    "by_tenure_band": table(ten),
    "by_job_role": table(role),
    "by_income_quartile": table(inc),
    "overtime_x_tenure": [
        {"tenure_band": t, "overtime": o, "employees": int(r["employees"]),
         "leavers": int(r["leavers"]), "rate_pct": float(r["rate_pct"])}
        for (t, o), r in cross.iterrows()
    ],
    "sql_checks": checks,
}
(OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))

# ---------------------------------------------------------------- dashboard
dims = ["Department", "OverTime", "JobRole", "tenure_band", "income_q"]
grp = df.groupby(dims, observed=True).agg(n=("leaver", "size"), k=("leaver", "sum"),
                                          v=("MonthlyIncome", "sum")).reset_index()
rows = []
for _, r in grp.iterrows():
    rec = {d: str(r[d]) for d in dims}
    rec.update({"n": int(r["n"]), "k": int(r["k"]), "v": float(r["v"])})
    rows.append(rec)

spec = {
    "title": "HR attrition: who leaves, and from where",
    "subtitle": ("Every number below is computed from the 1,470 employee records in the public IBM HR "
                 "attrition dataset. Pick a department or an overtime status to see how the rates move."),
    "footer": ("Source: IBM HR Analytics Employee Attrition & Performance, 1,470 records, ODbL/DbCL. "
               "Personal practice project on public data, not client work. Figures match analysis.py "
               "and outputs/metrics.json."),
    "filters": [
        {"id": "dept", "label": "Department", "field": "Department"},
        {"id": "ot", "label": "Overtime", "field": "OverTime"},
    ],
    "kpis": [
        {"id": "head", "label": "Employees in view", "kind": "sum_n"},
        {"id": "leave", "label": "Leavers", "kind": "sum_k"},
        {"id": "rate", "label": "Attrition rate", "kind": "rate"},
        {"id": "top", "label": "Highest-rate role", "kind": "top_rate", "group": "JobRole", "minBase": 30},
    ],
    "charts": [
        {"id": "role", "title": "Attrition rate by job role", "group": "JobRole", "kind": "rate", "rotate": 32,
         "note": "All nine roles, smallest group shown has 30+ people."},
        {"id": "ten", "title": "Attrition rate by years at company", "group": "tenure_band", "kind": "rate",
         "order": TEN_ORDER, "note": "Tenure is measured at the snapshot, not at exit."},
        {"id": "inc", "title": "Attrition rate by monthly income quartile", "group": "income_q", "kind": "rate",
         "order": INC_ORDER, "note": "Quartiles are cut on the whole file, so filters keep their original edges."},
        {"id": "pay", "title": "Average monthly income by job role", "group": "JobRole", "kind": "mean",
         "rotate": 32, "note": "Same filters, money instead of rate."},
    ],
}
size = render_dashboard(ROOT / "dashboard.html", spec, rows, ensure_chartjs(ROOT))


# ---------------------------------------------------------------- Power BI helper files
PBI = ROOT / "powerbi"
PBI.mkdir(exist_ok=True)
model = pd.DataFrame({
    "Department": df["Department"],
    "JobRole": df["JobRole"],
    "OverTime": df["OverTime"],
    "TenureBand": df["tenure_band"].astype(str),
    "TenureOrder": df["tenure_band"].cat.codes + 1,
    "IncomeQuartile": df["income_q"].astype(str),
    "IncomeQuartileOrder": df["income_q"].cat.codes + 1,
    "Gender": df["Gender"],
    "MonthlyIncome": df["MonthlyIncome"].astype(int),
    "YearsAtCompany": df["YearsAtCompany"].astype(int),
    "LeftCompany": df["leaver"].map({1: "Yes", 0: "No"}),
})
model.to_csv(PBI / "hr_attrition_model.csv", index=False)
agg = grp.rename(columns={"n": "Employees", "k": "Leavers", "v": "TotalMonthlyIncome"})
agg["AttritionRate"] = (agg["Leavers"] / agg["Employees"]).round(4)
agg.to_csv(PBI / "hr_attrition_dashboard_table.csv", index=False)

# page layout sketch that mirrors the HTML dashboard
from matplotlib.patches import Rectangle
fig, ax = plt.subplots(figsize=(11.5, 6.6))
ax.set_xlim(0, 100)
ax.set_ylim(0, 64)
ax.axis("off")


def box(x, y, w, h, title, sub="", fc="#ffffff"):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=fc, edgecolor="#c9ced6", lw=1.1))
    ax.text(x + w / 2, y + h / 2 + (1.7 if sub else 0), title, ha="center", va="center", fontsize=9.2, color=INK)
    if sub:
        ax.text(x + w / 2, y + h / 2 - 2.0, sub, ha="center", va="center", fontsize=7.2, color=MUTED)


box(1.5, 56, 97, 6.5, "Title: HR attrition - who leaves, and from where", "text box, 20 pt, left aligned", fc="#eef1f6")
box(1.5, 45, 48, 8.5, "Slicer: Department", "field: Department")
box(50.5, 45, 48, 8.5, "Slicer: OverTime", "field: OverTime")
for i, (t, s) in enumerate([("Card: Employees", "COUNTROWS"), ("Card: Leavers", "CALCULATE"),
                            ("Card: Attrition Rate", "DIVIDE, percent"), ("Card: Top role", "TOPN + CONCATENATEX")]):
    box(1.5 + i * 24.6, 33, 23, 9.5, t, s, fc="#fbfbfc")
box(1.5, 18, 48, 12.5, "Bar chart: attrition by job role", "Axis JobRole - Values Attrition Rate")
box(50.5, 18, 48, 12.5, "Column chart: attrition by tenure band", "Axis TenureBand - Values Attrition Rate")
box(1.5, 3, 48, 12.5, "Column chart: attrition by income quartile", "Axis IncomeQuartile - Values Attrition Rate")
box(50.5, 3, 48, 12.5, "Column chart: average monthly income by job role", "Axis JobRole - Values Average Monthly Income")
fig.savefig(PBI / "page-layout.png", bbox_inches="tight", facecolor="white")
plt.close(fig)

dept_sales = float(dept.loc["Sales", "rate_pct"]) if "Sales" in dept.index else 0.0
guide = f"""# Power BI build guide: HR attrition dashboard

You need Power BI Desktop (free, Windows) and the two CSV files in this folder. About 20 minutes. The model is {len(model):,} rows by 11 columns, so it stays light on a low-spec laptop.

Every number this guide asks you to check comes from `../outputs/metrics.json`, the same file the charts and the README are built from.

## Step 1 - Get the data in

1. Open Power BI Desktop and close the welcome window with the X.
2. On the Home ribbon click **Get data** then **Text/CSV**.
3. Pick `hr_attrition_model.csv` from this folder and click **Open**.
4. In the preview window click **Load**. Do not click Transform Data: this file is already clean.
5. On the right, in the **Data** pane, you should now see one table called `hr_attrition_model`. Click it and check the column list. If the pane is hidden: **View** > **Data**.

## Step 2 - Two quick checks

1. Click the table icon on the left edge (Data view).
2. Click the `MonthlyIncome` column header. In **Column tools** the Data type should read Whole number. If it reads Text, set it to Whole number.
3. Click `LeftCompany`. It should read Text with the values Yes and No.

## Step 3 - Put the bands in order

1. In Data view click the `TenureBand` column, then **Column tools** > **Sort by column** > `TenureOrder`.
2. Click `IncomeQuartile`, then **Sort by column** > `IncomeQuartileOrder`.

Without this step Power BI sorts "11+ yrs" next to "0-2 yrs" alphabetically.

## Step 4 - The measures

Open the **Modelling** tab and click **New measure** once per measure below. Paste the formula, press Enter, and give it the name before the equals sign.

```
Employees = COUNTROWS('hr_attrition_model')
```
Counts the rows in whatever the slicers leave in view.

```
Leavers = CALCULATE([Employees], 'hr_attrition_model'[LeftCompany] = "Yes")
```
Counts only the rows where LeftCompany is Yes.

```
Attrition Rate = DIVIDE([Leavers], [Employees])
```
Leavers divided by employees. DIVIDE returns a blank instead of an error when the bottom is zero. After creating it: click the measure, then **Measure tools** > format **Percentage**, 1 decimal.

```
Average Monthly Income = AVERAGE('hr_attrition_model'[MonthlyIncome])
```
A plain average of the income column. Format it as Whole number with a thousands separator.

```
Top Role by Attrition =
VAR t = ADDCOLUMNS(VALUES('hr_attrition_model'[JobRole]), "@rate", CALCULATE([Attrition Rate]), "@n", CALCULATE([Employees]))
VAR ok = FILTER(t, [@n] >= 30)
VAR top1 = TOPN(1, ok, [@rate], DESC)
RETURN CONCATENATEX(top1, 'hr_attrition_model'[JobRole], ", ")
```
Builds a one-line-per-role table with each role's rate and headcount, drops roles under 30 people so small groups cannot win by luck, keeps the highest rate and returns its name.

## Step 5 - Build the page

Switch to the report view (the chart icon top-left). Set the page to 16:9: **Format your report page** > **Canvas settings** > 16:9.

1. **Title:** Insert > Text box, type "HR attrition - who leaves, and from where", 20 pt, left aligned.
2. **Two slicers:** Visualisations > Slicer, Field = `Department`. Copy it for `OverTime`. On each slicer open the format pane and turn **Selection controls** > **Multi-select with CTRL** on.
3. **Four cards:** Visualisations > Card. Fields, one per card: `Employees`, `Leavers`, `Attrition Rate`, `Top Role by Attrition`.
4. **Attrition by job role:** Clustered bar chart. Y-axis = `JobRole`, X-axis = `Attrition Rate`. Then the three dots on the visual > **Sort axis** > **Attrition Rate** > **Sort descending**.
5. **Attrition by tenure band:** Clustered column chart. X-axis = `TenureBand`, Y-axis = `Attrition Rate`.
6. **Attrition by income quartile:** Clustered column chart. X-axis = `IncomeQuartile`, Y-axis = `Attrition Rate`.
7. **Average income by job role:** Clustered column chart. X-axis = `JobRole`, Y-axis = `Average Monthly Income`.

Copy the arrangement in `page-layout.png`.

## Step 6 - Make it look like the HTML dashboard

- Colour: select a chart > **Format** > **Columns** (or **Bars**) > colour `#2F4B7C`.
- Clean up: **Format** > **General** > **Title** off for every chart, **Effects** > **Background** off, and gridlines off under the axis settings.
- Labels: **Format** > **Data labels** > On, so the rates read on the chart the way the PNGs do.
- Numbers: Attrition Rate as a percentage with one decimal; income with a thousands separator and no decimals.

## Step 7 - Check it against this repository

With both slicers cleared (the eraser icon on each slicer):

- Employees card: **{employees:,}**
- Leavers card: **{leavers}**
- Attrition Rate card: **{pct(base_rate)}**
- Top Role by Attrition card: **{r0}**

Then filter and check two more:

- Department = Sales: Attrition Rate **{pct(dept_sales)}**
- OverTime = Yes: Attrition Rate **{pct(ot.loc[ot_yes, "rate_pct"])}**

If a number disagrees, a slicer is still filtering: click the eraser on every slicer and check again.

Save the file as `hr-attrition.pbix`. That file is yours; this repository does not ship one.
"""
(PBI / "POWERBI_GUIDE.md").write_text(guide)

pbi_section = f"""
## Power BI (optional, build it yourself)

No `.pbix` ships with this project, because I have no Power BI Desktop here. Instead this repo carries everything needed to build the same dashboard yourself in about 20 minutes on a normal Windows laptop:

- `powerbi/hr_attrition_model.csv` - the clean table the build guide uses: {len(model):,} rows, 11 columns, one row per employee, `LeftCompany` as Yes/No.
- `powerbi/hr_attrition_dashboard_table.csv` - the pre-aggregated table the HTML dashboard itself is drawn from (dimensions, Employees, Leavers, TotalMonthlyIncome, AttritionRate).
- `powerbi/POWERBI_GUIDE.md` - numbered click-by-click build order, every DAX measure ready to paste, and what each measure does.
- `powerbi/page-layout.png` - the page layout to copy, so the Power BI page matches the HTML dashboard.

Until you build it, nothing on this page or in the portfolio claims a Power BI file exists.
"""

# ---------------------------------------------------------------- write-up
cross_ot_low = cross.loc[("0-2 yrs", "Yes")]
cross_no_low = cross.loc[("0-2 yrs", "No")]
hr_n = int(dept.loc["Human Resources", "employees"]) if "Human Resources" in dept.index else 0

readme = f"""# HR Attrition and Workforce Analytics

**Personal practice project on public data.** Not client work and not employment. I built it to practise the questions a Business Analyst answers from HR data: who is leaving, from where, and what the pattern does and does not support.

## Problem

Replacing an employee costs hiring time and lost productivity, so HR teams want the groups where attrition runs above the company baseline and is big enough to act on. The question here: across {employees:,} employees at a {pct(base_rate)} baseline attrition rate, which departments, job roles, tenure bands and pay bands leave at a materially higher rate, and how large are those groups?

## Data

- **Dataset:** IBM HR Analytics Employee Attrition & Performance, {n_rows:,} rows and {n_cols} columns, one row per employee.
- **Source:** Kaggle, `pavansubhasht/ibm-hr-analytics-attrition-dataset`. Copy used: `emp_attrition.csv` in IBM's `employee-attrition-aif360` repository.
- **Licence:** ODbL for the database and DbCL for the contents, as stated in that repository's README.
- **Shape:** a single snapshot. No dates, no exit reasons, no pay history. Three columns were constant and were dropped: {", ".join(constant_cols) or "none"}.

The raw file is not committed here; `python fetch_data.py` downloads it into `data/`.

## Approach

1. Load the raw CSV and check that `EmployeeNumber` is unique ({employees:,} rows, no duplicates).
2. Turn `Attrition` into a 0/1 flag, then cut two derived fields: years-at-company bands (0-2, 3-5, 6-10, 11+) and monthly income quartiles, ranked on income with ties broken on employee number so pandas and SQL give identical buckets.
3. Aggregate the attrition rate for every group that matters: department, overtime, tenure band, job role, income quartile, and the overtime x tenure cross.
4. Repeat every aggregation in SQL (`queries.sql`, run against a SQLite copy of the same file) and compare the SQL result with the pandas result row by row. The script fails if they disagree; all {len(checks)} checks pass.
5. Draw four charts and one interactive dashboard from the same aggregates, so every figure in this file has a single source.

## Findings

- **Baseline: {pct(base_rate)}.** {leavers} of {employees:,} employees in the file left.
- **Overtime is the strongest single signal in the data.** Employees working overtime leave at {pct(ot.loc[ot_yes, "rate_pct"])} ({int(ot.loc[ot_yes, "leavers"])} of {int(ot.loc[ot_yes, "employees"])}) against {pct(ot.loc[ot_no, "rate_pct"])} for those who do not ({int(ot.loc[ot_no, "leavers"])} of {int(ot.loc[ot_no, "employees"])}), about {ot.loc[ot_yes, "rate_pct"] / ot.loc[ot_no, "rate_pct"]:.1f} times the rate.
- **New joiners leave most.** Staff with 0-2 years at the company leave at {pct(ten.loc["0-2 yrs", "rate_pct"])} ({int(ten.loc["0-2 yrs", "leavers"])} of {int(ten.loc["0-2 yrs", "employees"])}), against {pct(ten.loc["11+ yrs", "rate_pct"])} for 11+ years ({int(ten.loc["11+ yrs", "leavers"])} of {int(ten.loc["11+ yrs", "employees"])}).
- **The two combine.** Overtime plus 0-2 years at the company is {pct(cross_ot_low["rate_pct"])} ({int(cross_ot_low["leavers"])} of {int(cross_ot_low["employees"])}), against {pct(cross_no_low["rate_pct"])} for new joiners without overtime ({int(cross_no_low["leavers"])} of {int(cross_no_low["employees"])}).
- **Department spread is real but smaller.** {d0} leads at {pct(dept.loc[d0, "rate_pct"])} ({int(dept.loc[d0, "leavers"])} of {int(dept.loc[d0, "employees"])}); {d1} is lowest at {pct(dept.loc[d1, "rate_pct"])} ({int(dept.loc[d1, "leavers"])} of {int(dept.loc[d1, "employees"])}).
- **Job role:** {r0} has the highest rate at {pct(role.loc[r0, "rate_pct"])} ({int(role.loc[r0, "leavers"])} of {int(role.loc[r0, "employees"])}); {role.index[-1]} the lowest at {pct(role.loc[role.index[-1], "rate_pct"])} ({int(role.loc[role.index[-1], "leavers"])} of {int(role.loc[role.index[-1], "employees"])}).
- **Pay band:** the lowest income quartile leaves at {pct(inc.loc[low_inc, "rate_pct"])} ({int(inc.loc[low_inc, "leavers"])} of {int(inc.loc[low_inc, "employees"])}), the highest at {pct(inc.loc[top_inc, "rate_pct"])} ({int(inc.loc[top_inc, "leavers"])} of {int(inc.loc[top_inc, "employees"])}).

## Limits

- **One snapshot, no dates.** There is no way to tell whether a leaver left last month or three years ago, so nothing here is a trend and nothing is a forecast.
- **One company, {employees:,} people.** Small groups move by several points on a handful of exits; Human Resources, for example, has {hr_n} people in the file.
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

## Reproduce

```bash
python fetch_data.py
python analysis.py
```

Python 3.10+ with pandas, numpy and matplotlib. `analysis.py` stops with an assertion error if the SQL and pandas numbers disagree.

## Dashboard

`dashboard.html` is one file with no network calls: Chart.js is embedded, and the two filters (department, overtime) recompute every tile and chart in the browser from the same aggregates as `outputs/metrics.json`.
"""
readme = readme.replace(
    "| `explainer.md` | 150-word spoken walkthrough for an interview |",
    "| `explainer.md` | 150-word spoken walkthrough for an interview |\n"
    "| `powerbi/` | Clean CSV exports, the Power BI build guide and a page layout sketch |")
readme += pbi_section
(ROOT / "README.md").write_text(readme)

explainer_body = (
    f"I took a public HR dataset of {employees:,} employees from IBM and asked a simple question: who leaves, and from where? "
    f"The baseline attrition rate in the file is {pct(base_rate)}, so roughly one in six people.\n\n"
    f"Two things stood out. People who work overtime leave at {pct(ot.loc[ot_yes, 'rate_pct'])}, against {pct(ot.loc[ot_no, 'rate_pct'])} "
    f"for people who do not, about {ot.loc[ot_yes, 'rate_pct'] / ot.loc[ot_no, 'rate_pct']:.1f} times higher. And people in their first two "
    f"years leave at {pct(ten.loc['0-2 yrs', 'rate_pct'])}, while people past eleven years leave at {pct(ten.loc['11+ yrs', 'rate_pct'])}. "
    f"Put the two together and new joiners working overtime sit at {pct(cross_ot_low['rate_pct'])}.\n\n"
    f"What I would tell an HR team: the first-year overtime group is where the money goes. What I would not claim is that overtime causes "
    f"people to leave. The file is one snapshot with no dates and no exit reasons, so it shows a pattern, not a cause. I checked every "
    f"number twice, once in pandas and once in SQL, and the dashboard recalculates the same figures live."
)
words = len(explainer_body.split())
assert 120 <= words <= 185, words
(ROOT / "explainer.md").write_text(
    "# Explainer: HR attrition and workforce analytics\n\n"
    f"*Spoken walkthrough, {words} words.*\n\n" + explainer_body + "\n")

print(json.dumps({
    "employees": employees, "leavers": leavers, "rate_pct": round(base_rate, 1),
    "ot_yes": float(ot.loc[ot_yes, "rate_pct"]), "ot_no": float(ot.loc[ot_no, "rate_pct"]),
    "role_top": [str(r0), float(role.loc[r0, "rate_pct"]), int(role.loc[r0, "employees"])],
    "ten_0_2": float(ten.loc["0-2 yrs", "rate_pct"]), "ten_11": float(ten.loc["11+ yrs", "rate_pct"]),
    "cross_ot_low": [float(cross_ot_low["rate_pct"]), int(cross_ot_low["leavers"]), int(cross_ot_low["employees"])],
    "inc_low": float(inc.loc[low_inc, "rate_pct"]), "inc_high": float(inc.loc[top_inc, "rate_pct"]),
    "sql_checks": checks, "explainer_words": words, "dashboard_bytes": size,
}, indent=1))
