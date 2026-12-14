-- name: incident_count
SELECT COUNT(*) AS unique_incidents FROM incidents;
-- name: event_count
SELECT COUNT(*) AS event_records FROM incident_events;
-- name: monthly_intake
SELECT * FROM monthly_volume ORDER BY month;
-- name: daily_intake
SELECT * FROM daily_volume ORDER BY day;
-- name: priority_distribution
SELECT * FROM priority_volume ORDER BY opening_priority;
-- name: category_distribution
SELECT * FROM category_volume ORDER BY incidents DESC, opening_category;
-- name: support_group_workload
SELECT * FROM support_group_workload ORDER BY incidents DESC, opening_group;
-- name: mean_resolution
SELECT COUNT(final_resolution_hours) AS measured, AVG(final_resolution_hours) AS hours FROM incidents;
-- name: median_resolution
SELECT * FROM resolution_median;
-- name: duration_by_priority
SELECT opening_priority, COUNT(*) AS incidents, COUNT(final_resolution_hours) AS measured,
       AVG(final_resolution_hours) AS mean_hours FROM incident_analysis GROUP BY opening_priority;
-- name: duration_by_category
SELECT opening_category, COUNT(*) AS incidents, COUNT(final_resolution_hours) AS measured,
       AVG(final_resolution_hours) AS mean_hours FROM incident_analysis GROUP BY opening_category;
-- name: recorded_sla_distribution
SELECT final_recorded_sla_indicator AS recorded_flag, COUNT(*) AS incidents
FROM incidents GROUP BY recorded_flag;
-- name: recorded_sla_by_priority
SELECT opening_priority, final_recorded_sla_indicator AS recorded_flag, COUNT(*) AS incidents
FROM incident_analysis GROUP BY opening_priority, recorded_flag;
-- name: recorded_sla_by_opening_group
SELECT opening_group, final_recorded_sla_indicator AS recorded_flag, COUNT(*) AS incidents
FROM incident_analysis GROUP BY opening_group, recorded_flag;
-- name: reassignment_frequency
SELECT final_reassignment_count AS reassignments, COUNT(*) AS incidents
FROM incidents GROUP BY reassignments ORDER BY reassignments;
-- name: reopen_frequency
SELECT final_reopen_count AS reopens, COUNT(*) AS incidents FROM incidents GROUP BY reopens ORDER BY reopens;
-- name: high_volume_opening_groups
SELECT opening_group, COUNT(*) AS incidents FROM incident_analysis
WHERE opening_group <> 'Unknown' GROUP BY opening_group HAVING COUNT(*) >= 500
ORDER BY incidents DESC, opening_group;
-- name: peak_reporting_hours
SELECT initial_opening_hour AS hour, COUNT(*) AS incidents FROM incidents
GROUP BY hour ORDER BY incidents DESC, hour;
-- name: recurring_categories
WITH ranked AS (
    SELECT *, DENSE_RANK() OVER (ORDER BY incidents DESC) AS volume_rank
    FROM category_volume WHERE opening_category <> 'Unknown'
)
SELECT * FROM ranked WHERE volume_rank <= 10 ORDER BY volume_rank, opening_category;
-- name: reassignments_and_duration
SELECT final_reassignment_count AS reassignments, COUNT(*) AS incidents,
       COUNT(final_resolution_hours) AS measured, AVG(final_resolution_hours) AS mean_hours
FROM incidents GROUP BY reassignments ORDER BY reassignments;
-- name: rolling_weekly_intake
SELECT day, incidents, CASE WHEN COUNT(*) OVER week = 7 THEN AVG(incidents) OVER week END AS seven_day_mean
FROM daily_volume WINDOW week AS (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) ORDER BY day;
-- name: ticket_class_mix
SELECT category_truth, split, COUNT(*) AS tickets, SUM(evaluation_eligible) AS eligible
FROM support_tickets GROUP BY category_truth, split ORDER BY category_truth, split;
-- name: synthetic_labor
SELECT c.currency, COUNT(*) AS costed_tickets, SUM(c.labor_cost) AS total_labor_cost,
       AVG(c.labor_cost) AS average_labor_cost
FROM demo_tickets t INNER JOIN demo_costs c USING(ticket_id) GROUP BY currency;
-- name: synthetic_requester_feedback
SELECT COUNT(*) AS closed_tickets, COUNT(f.rating) AS responses, AVG(f.rating) AS mean_rating,
       AVG(CASE WHEN f.rating IS NOT NULL THEN f.rating >= 4 END) AS favorable_share
FROM demo_tickets t LEFT JOIN demo_feedback f USING(ticket_id) WHERE t.state = 'Closed';
