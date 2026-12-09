# Power BI build guide: HR attrition dashboard

You need Power BI Desktop (free, Windows) and the two CSV files in this folder. About 20 minutes. The model is 1,470 rows by 11 columns, so it stays light on a low-spec laptop.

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

- Employees card: **1,470**
- Leavers card: **237**
- Attrition Rate card: **16.1%**
- Top Role by Attrition card: **Sales Representative**

Then filter and check two more:

- Department = Sales: Attrition Rate **20.6%**
- OverTime = Yes: Attrition Rate **30.5%**

If a number disagrees, a slicer is still filtering: click the eraser on every slicer and check again.

Save the file as `hr-attrition.pbix`. That file is yours; this repository does not ship one.
