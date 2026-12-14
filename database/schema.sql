CREATE TABLE incidents (
    number TEXT PRIMARY KEY,
    source TEXT NOT NULL CHECK (source = 'uci_498'),
    opened_at TEXT,
    order_uncertain INTEGER CHECK (order_uncertain IN (0,1)),
    initial_snapshot_available INTEGER CHECK (initial_snapshot_available IN (0,1)),
    initial_opening_hour INTEGER,
    initial_day_of_week INTEGER,
    initial_month INTEGER,
    initial_priority TEXT,
    initial_urgency TEXT,
    initial_impact TEXT,
    final_resolved_at TEXT,
    final_closed_at TEXT,
    final_reassignment_count INTEGER CHECK (final_reassignment_count >= 0),
    final_reopen_count INTEGER CHECK (final_reopen_count >= 0),
    final_recorded_sla_indicator INTEGER CHECK (final_recorded_sla_indicator IN (0,1)),
    final_resolution_hours REAL CHECK (final_resolution_hours >= 0),
    final_closure_hours REAL CHECK (final_closure_hours >= 0)
) STRICT;

CREATE TABLE incident_events (
    number TEXT NOT NULL REFERENCES incidents(number),
    incident_state TEXT,
    active INTEGER CHECK (active IN (0,1)),
    reassignment_count INTEGER CHECK (reassignment_count >= 0),
    reopen_count INTEGER CHECK (reopen_count >= 0),
    sys_mod_count INTEGER CHECK (sys_mod_count >= 0),
    made_sla INTEGER CHECK (made_sla IN (0,1)),
    caller_id TEXT,
    opened_by TEXT,
    opened_at TEXT,
    sys_created_by TEXT,
    sys_created_at TEXT,
    sys_updated_by TEXT,
    sys_updated_at TEXT,
    contact_type TEXT,
    location TEXT,
    category TEXT,
    subcategory TEXT,
    u_symptom TEXT,
    cmdb_ci TEXT,
    impact TEXT,
    urgency TEXT,
    priority TEXT,
    assignment_group TEXT,
    assigned_to TEXT,
    knowledge INTEGER CHECK (knowledge IN (0,1)),
    u_priority_confirmation INTEGER CHECK (u_priority_confirmation IN (0,1)),
    notify TEXT,
    problem_id TEXT,
    rfc TEXT,
    vendor TEXT,
    caused_by TEXT,
    closed_code TEXT,
    resolved_by TEXT,
    resolved_at TEXT,
    closed_at TEXT,
    source_row INTEGER PRIMARY KEY,
    source TEXT NOT NULL CHECK (source = 'uci_498')
) STRICT;

CREATE TABLE support_tickets (
    id TEXT PRIMARY KEY,
    text TEXT NOT NULL,
    category_truth TEXT NOT NULL,
    split TEXT NOT NULL CHECK (split IN ('train','test')),
    exact_text_overlap INTEGER NOT NULL CHECK (exact_text_overlap IN (0,1)),
    normalized_text_overlap INTEGER NOT NULL CHECK (normalized_text_overlap IN (0,1)),
    evaluation_eligible INTEGER NOT NULL CHECK (evaluation_eligible IN (0,1)),
    source TEXT NOT NULL CHECK (source = 'zenodo_7648117')
) STRICT;

CREATE TABLE demo_departments (
    department_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    source TEXT NOT NULL CHECK (source = 'synthetic_demo')
) STRICT;

CREATE TABLE demo_employees (
    employee_id TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    department_id TEXT NOT NULL REFERENCES demo_departments(department_id),
    source TEXT NOT NULL CHECK (source = 'synthetic_demo')
) STRICT;

CREATE TABLE demo_engineers (
    engineer_id TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    department_id TEXT NOT NULL REFERENCES demo_departments(department_id),
    source TEXT NOT NULL CHECK (source = 'synthetic_demo')
) STRICT;

CREATE TABLE demo_sla_policies (
    policy_id TEXT PRIMARY KEY,
    priority TEXT NOT NULL,
    elapsed_target_hours REAL NOT NULL CHECK (elapsed_target_hours >= 0),
    source TEXT NOT NULL CHECK (source = 'synthetic_demo')
) STRICT;

CREATE TABLE demo_tickets (
    ticket_id TEXT PRIMARY KEY,
    employee_id TEXT NOT NULL REFERENCES demo_employees(employee_id),
    engineer_id TEXT NOT NULL REFERENCES demo_engineers(engineer_id),
    policy_id TEXT NOT NULL REFERENCES demo_sla_policies(policy_id),
    state TEXT NOT NULL,
    source TEXT NOT NULL CHECK (source = 'synthetic_demo')
) STRICT;

CREATE TABLE demo_costs (
    ticket_id TEXT PRIMARY KEY REFERENCES demo_tickets(ticket_id),
    work_hours REAL NOT NULL CHECK (work_hours >= 0),
    hourly_rate REAL NOT NULL CHECK (hourly_rate >= 0),
    labor_cost REAL NOT NULL CHECK (labor_cost >= 0) CHECK (abs(labor_cost - work_hours * hourly_rate) < 0.005),
    currency TEXT NOT NULL,
    source TEXT NOT NULL CHECK (source = 'synthetic_demo')
) STRICT;

CREATE TABLE demo_feedback (
    ticket_id TEXT PRIMARY KEY REFERENCES demo_tickets(ticket_id),
    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    source TEXT NOT NULL CHECK (source = 'synthetic_demo')
) STRICT;

CREATE INDEX event_order ON incident_events(number, sys_updated_at, sys_mod_count, source_row);

CREATE INDEX opening_time ON incidents(opened_at);

CREATE INDEX ticket_class ON support_tickets(split, category_truth);
