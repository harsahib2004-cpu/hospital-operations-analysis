-- KPI 1: READMISSION RATE ANALYSIS 

WITH AdmissionGaps AS (
    -- This CTE calculates the time since the last discharge for each patient admission.
    SELECT
        AdmissionID,
        PatientID,
        Department,
        PrimaryDiagnosis,
        AdmissionDate,
        -- Use the LAG window function to get the previous discharge date for the same patient.
        LAG(admissions.ActualDischargeDate, 1) OVER w AS PreviousDischargeDate
    FROM
        Admissions

    WINDOW w AS (PARTITION BY PatientID ORDER BY AdmissionDate)
),
ReadmissionFlags AS (
    -- This CTE flags an admission as a readmission if it occurred within 30 days.
    SELECT
        *,
        DATEDIFF(AdmissionDate, PreviousDischargeDate) AS DaysSinceLastDischarge,
        CASE
            WHEN DATEDIFF(AdmissionDate, PreviousDischargeDate) <= 30 THEN 1
            ELSE 0
        END AS IsReadmission
    FROM
        AdmissionGaps
)
-- Final combined query using UNION ALL
SELECT
    'Overall' AS KpiCategory,
    'All Departments' AS Detail,
    (SUM(IsReadmission) * 100.0 / COUNT(*)) AS ReadmissionRate_Percent
FROM
    ReadmissionFlags

UNION ALL

SELECT
    'By Department' AS KpiCategory,
    Department AS Detail,
    (AVG(IsReadmission) * 100.0) AS ReadmissionRate_Percent
FROM
    ReadmissionFlags
GROUP BY
    Department

UNION ALL

SELECT
    'By Diagnosis' AS KpiCategory,
    PrimaryDiagnosis AS Detail,
    (AVG(IsReadmission) * 100.0) AS ReadmissionRate_Percent
FROM
    ReadmissionFlags
GROUP BY
    PrimaryDiagnosis
ORDER BY
    KpiCategory, ReadmissionRate_Percent DESC;


-- KPI 2: AVERAGE LENGTH OF STAY (ALOS)

-- Overall Average Length of Stay
SELECT
    AVG(DATEDIFF(ActualDischargeDate, AdmissionDate)) AS Overall_ALOS_Days
FROM
    Admissions;

-- ALOS by Department
SELECT
    Department,
    AVG(DATEDIFF(DischargeDate, AdmissionDate)) AS ALOS_Days
FROM
    Admissions
GROUP BY
    Department
ORDER BY
    ALOS_Days DESC;

-- ALOS by Patient Outcome
SELECT
    Outcome,
    AVG(DATEDIFF(DischargeDate, AdmissionDate)) AS ALOS_Days
FROM
    Admissions
GROUP BY
    Outcome
ORDER BY
    ALOS_Days DESC;


-- KPI 3: TREATMENT COST ANALYSIS


-- Total Cost by Department
SELECT
    a.Department,
    SUM(b.Cost) AS TotalCost
FROM
    Billings b
JOIN
    Admissions a ON b.AdmissionID = a.AdmissionID
GROUP BY
    a.Department
ORDER BY
    TotalCost DESC;

-- Average Cost per Patient
WITH PatientTotalCost AS (
    SELECT
        a.PatientID,
        SUM(b.Cost) AS TotalPatientCost
    FROM
        Billings b
    JOIN
        Admissions a ON b.AdmissionID = a.AdmissionID
    GROUP BY
        a.PatientID
)
SELECT
    AVG(TotalPatientCost) AS AverageCostPerPatient
FROM
    PatientTotalCost;

-- Average Cost per Treatment
SELECT
    t.TreatmentName,
    AVG(b.Cost) AS AverageCost
FROM
    Billings b
JOIN
    Treatments t ON b.TreatmentID = t.TreatmentID
GROUP BY
    t.TreatmentName
ORDER BY
    AverageCost DESC;



-- KPI 4: BED OCCUPANCY RATE
-- NOTE: Since this is an AI generated database, the occupancy rate numbers seem implausible due to simple code for bed numbers
-- Overall Bed Occupancy Rate
SELECT
    LEAST(
        100.0,
        (SUM(DATEDIFF(DischargeDate, AdmissionDate)) * 100.0) /
        ((SELECT COUNT(DISTINCT BedNumber) FROM Admissions) * 181)
    ) AS OverallBedOccupancy_Percent
FROM
    Admissions;

-- Bed Occupancy Rate by Department
WITH DepartmentMetrics AS (
    SELECT
        Department,
        SUM(DATEDIFF(DischargeDate, AdmissionDate)) AS TotalPatientDays,
        COUNT(DISTINCT BedNumber) AS NumberOfBeds
    FROM
        Admissions
    GROUP BY
        Department
)
SELECT
    Department,
    LEAST(
        100.0,
        (TotalPatientDays * 100.0) / (NumberOfBeds * 181)
    ) AS DepartmentBedOccupancy_Percent
FROM
    DepartmentMetrics
ORDER BY
    DepartmentBedOccupancy_Percent DESC;


-- KPI 5: PATIENT OUTCOME ANALYSIS
-- Outcome Counts by Department
SELECT
    Department,
    Outcome,
    COUNT(*) AS NumberOfPatients
FROM
    Admissions
GROUP BY
    Department,
    Outcome
ORDER BY
    Department,
    NumberOfPatients DESC;

-- Outcome Counts by Treatment
-- This requires joining three tables
SELECT
    t.TreatmentName,
    a.Outcome,
    COUNT(DISTINCT a.PatientID) AS NumberOfPatients
FROM
    Admissions a
JOIN
    Treatments t ON a.AdmissionID = t.AdmissionID
GROUP BY
    t.TreatmentName,
    a.Outcome
ORDER BY
    t.TreatmentName,
    NumberOfPatients DESC;


-- KPI 6: PATIENT AND TREATMENT PROFILE ANALYSIS

-- 6.1: Average Patient Age by Department
-- This helps understand the demographic profile of each department's patient base.
SELECT
    a.Department,
    AVG(DATEDIFF(a.AdmissionDate, p.DateOfBirth) / 365.25) AS AverageAge
FROM
    Admissions a
JOIN
    Patients p ON a.PatientID = p.PatientID
GROUP BY
    a.Department
ORDER BY
    AverageAge DESC;

-- 6.2: Most Frequent Treatments (Top 5)
-- This helps with resource planning and identifying the most common procedures.
SELECT
    TreatmentName,
    COUNT(*) AS NumberOfTimesPerformed
FROM
    Treatments
GROUP BY
    TreatmentName
ORDER BY
    NumberOfTimesPerformed DESC
LIMIT 5;

-- 6.3: Average Cost per Outcome by Department
-- This is a key efficiency metric, showing the average cost to achieve a certain outcome.
-- High costs for "Recovered" patients might indicate inefficiencies.
WITH AdmissionCosts AS (
    SELECT
        AdmissionID,
        SUM(Cost) AS TotalAdmissionCost
    FROM
        Billings
    GROUP BY
        AdmissionID
)
SELECT
    a.Department,
    a.Outcome,
    AVG(ac.TotalAdmissionCost) AS AverageCost
FROM
    Admissions a
JOIN
    AdmissionCosts ac ON a.AdmissionID = ac.AdmissionID
GROUP BY
    a.Department, a.Outcome
ORDER BY
    a.Department, a.Outcome;
    


