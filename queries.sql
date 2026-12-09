-- HR attrition: the queries behind every figure in the README.
-- Run by analysis.py against a SQLite copy of the raw CSV; each result is
-- checked against the pandas output in the same script.

-- @query: overall
SELECT COUNT(*) AS employees,
       SUM(CASE WHEN "Attrition" = 'Yes' THEN 1 ELSE 0 END) AS leavers
FROM employees;

-- @query: by_department
SELECT Department,
       COUNT(*) AS employees,
       SUM(CASE WHEN "Attrition" = 'Yes' THEN 1 ELSE 0 END) AS leavers,
       ROUND(100.0 * SUM(CASE WHEN "Attrition" = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1) AS rate_pct
FROM employees
GROUP BY Department
ORDER BY rate_pct DESC;

-- @query: by_overtime
SELECT "OverTime" AS overtime,
       COUNT(*) AS employees,
       SUM(CASE WHEN "Attrition" = 'Yes' THEN 1 ELSE 0 END) AS leavers,
       ROUND(100.0 * SUM(CASE WHEN "Attrition" = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1) AS rate_pct
FROM employees
GROUP BY "OverTime"
ORDER BY rate_pct DESC;

-- @query: by_tenure_band
WITH tagged AS (
  SELECT "Attrition" AS attrition,
         CASE WHEN "YearsAtCompany" <= 2  THEN '0-2 yrs'
              WHEN "YearsAtCompany" <= 5  THEN '3-5 yrs'
              WHEN "YearsAtCompany" <= 10 THEN '6-10 yrs'
              ELSE '11+ yrs' END AS tenure_band
  FROM employees
)
SELECT tenure_band,
       COUNT(*) AS employees,
       SUM(CASE WHEN attrition = 'Yes' THEN 1 ELSE 0 END) AS leavers,
       ROUND(100.0 * SUM(CASE WHEN attrition = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1) AS rate_pct
FROM tagged
GROUP BY tenure_band
ORDER BY tenure_band;

-- @query: by_overtime_tenure
WITH tagged AS (
  SELECT "Attrition" AS attrition, "OverTime" AS overtime,
         CASE WHEN "YearsAtCompany" <= 2  THEN '0-2 yrs'
              WHEN "YearsAtCompany" <= 5  THEN '3-5 yrs'
              WHEN "YearsAtCompany" <= 10 THEN '6-10 yrs'
              ELSE '11+ yrs' END AS tenure_band
  FROM employees
)
SELECT tenure_band, overtime,
       COUNT(*) AS employees,
       SUM(CASE WHEN attrition = 'Yes' THEN 1 ELSE 0 END) AS leavers,
       ROUND(100.0 * SUM(CASE WHEN attrition = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1) AS rate_pct
FROM tagged
GROUP BY tenure_band, overtime
ORDER BY tenure_band, overtime;

-- @query: by_job_role
SELECT "JobRole" AS job_role,
       COUNT(*) AS employees,
       SUM(CASE WHEN "Attrition" = 'Yes' THEN 1 ELSE 0 END) AS leavers,
       ROUND(100.0 * SUM(CASE WHEN "Attrition" = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1) AS rate_pct
FROM employees
GROUP BY "JobRole"
ORDER BY rate_pct DESC;

-- @query: by_income_quartile
-- Quartile by income rank, ties broken on EmployeeNumber, using the same
-- integer-division formula as analysis.py so both give identical buckets.
WITH r AS (
  SELECT "Attrition" AS attrition,
         ROW_NUMBER() OVER (ORDER BY "MonthlyIncome", "EmployeeNumber") AS rn,
         COUNT(*) OVER () AS n
  FROM employees
)
SELECT ((rn - 1) * 4) / n + 1 AS income_q,
       COUNT(*) AS employees,
       SUM(CASE WHEN attrition = 'Yes' THEN 1 ELSE 0 END) AS leavers,
       ROUND(100.0 * SUM(CASE WHEN attrition = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1) AS rate_pct
FROM r
GROUP BY income_q
ORDER BY income_q;

-- @query: overtime_low_tenure
WITH tagged AS (
  SELECT "Attrition" AS attrition, "OverTime" AS overtime, "YearsAtCompany" AS years
  FROM employees
)
SELECT overtime,
       CASE WHEN years <= 2 THEN '0-2 yrs' ELSE '3+ yrs' END AS tenure_group,
       COUNT(*) AS employees,
       SUM(CASE WHEN attrition = 'Yes' THEN 1 ELSE 0 END) AS leavers,
       ROUND(100.0 * SUM(CASE WHEN attrition = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1) AS rate_pct
FROM tagged
GROUP BY overtime, tenure_group
ORDER BY tenure_group, overtime;
