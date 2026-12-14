-- One row per incident. Only a verified intake snapshot can supply opening dimensions.
CREATE VIEW incident_analysis AS
SELECT i.*, COALESCE(e.category,'Unknown') AS opening_category,
       COALESCE(e.assignment_group,'Unknown') AS opening_group,
       COALESCE(i.initial_priority,'Unknown') AS opening_priority
FROM incidents i
LEFT JOIN incident_events e ON e.source_row = (
    SELECT x.source_row FROM incident_events x
    WHERE x.number = i.number AND i.initial_snapshot_available = 1
    ORDER BY x.sys_updated_at, x.sys_mod_count, x.source_row LIMIT 1
);

CREATE VIEW resolution_median AS
WITH ordered AS (
    SELECT final_resolution_hours AS hours,
           ROW_NUMBER() OVER (ORDER BY final_resolution_hours) AS pos,
           COUNT(*) OVER () AS n
    FROM incidents WHERE final_resolution_hours IS NOT NULL
)
SELECT AVG(hours) AS median_resolution_hours FROM ordered
WHERE pos IN ((n+1)/2,(n+2)/2);

CREATE VIEW historical_kpis AS
SELECT COUNT(*) AS total_incidents, (SELECT COUNT(*) FROM incident_events) AS total_events,
       COUNT(final_resolution_hours) AS measured_resolutions,
       AVG(final_resolution_hours) AS average_resolution_hours,
       (SELECT median_resolution_hours FROM resolution_median) AS median_resolution_hours,
       COUNT(final_recorded_sla_indicator) AS known_sla_flags,
       SUM(final_recorded_sla_indicator) AS recorded_true,
       AVG(final_recorded_sla_indicator) AS recorded_true_rate,
       COUNT(final_reopen_count) AS known_reopen_counts,
       SUM(final_reopen_count > 0) AS ever_reopened,
       AVG(final_reopen_count > 0) AS ever_reopened_rate,
       COUNT(final_reassignment_count) AS known_reassignment_counts,
       AVG(final_reassignment_count) AS average_reassignments
FROM incidents;

CREATE VIEW daily_volume AS
WITH RECURSIVE observed AS (
    SELECT date(opened_at) AS day, COUNT(*) AS incidents FROM incidents
    WHERE opened_at IS NOT NULL GROUP BY date(opened_at)
), days(day) AS (
    SELECT MIN(day) FROM observed HAVING COUNT(*) > 0
    UNION ALL SELECT date(day,'+1 day') FROM days WHERE day < (SELECT MAX(day) FROM observed)
)
SELECT days.day, COALESCE(observed.incidents,0) AS incidents
FROM days LEFT JOIN observed USING(day);

CREATE VIEW monthly_volume AS
SELECT substr(day,1,7) AS month, SUM(incidents) AS incidents FROM daily_volume GROUP BY month;

CREATE VIEW category_volume AS
SELECT opening_category, COUNT(*) AS incidents FROM incident_analysis GROUP BY opening_category;
CREATE VIEW priority_volume AS
SELECT opening_priority, COUNT(*) AS incidents FROM incident_analysis GROUP BY opening_priority;
CREATE VIEW support_group_workload AS
SELECT opening_group, COUNT(*) AS incidents FROM incident_analysis GROUP BY opening_group;
