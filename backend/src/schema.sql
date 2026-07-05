-- Enable pgvector extension if it exists
CREATE EXTENSION IF NOT EXISTS vector;

-- Locations master table
CREATE TABLE IF NOT EXISTS locations (
    id TEXT PRIMARY KEY,
    facility_name TEXT NOT NULL,
    floor TEXT NOT NULL,
    area_name TEXT NOT NULL,
    equipment_name TEXT NOT NULL
);

-- Fuman submissions table
CREATE TABLE IF NOT EXISTS fuman_submissions (
    id TEXT PRIMARY KEY,
    user_id TEXT,
    location_id TEXT REFERENCES locations(id),
    source_type TEXT NOT NULL, -- FUMAPO or SOUIKUFUU
    raw_text TEXT NOT NULL,
    symptoms JSONB NOT NULL, -- Answers to clarifying questions (5W1H)
    vector vector(1536), -- Nullable vector for future pgvector embeddings
    cluster_status TEXT NOT NULL, -- PENDING, ISOLATED, CLUSTERED
    business_category TEXT,
    submitted_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Common issues (Gold layer) table
CREATE TABLE IF NOT EXISTS common_issues (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    priority_score INTEGER NOT NULL DEFAULT 0,
    symptoms_summary TEXT NOT NULL,
    root_cause_analysis JSONB NOT NULL, -- Toyota 5 Whys structured
    suggested_actions JSONB NOT NULL,
    status TEXT NOT NULL, -- OPEN, IN_PROGRESS, RESOLVED
    leader_user_id TEXT,
    leader_name TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Resolution ideas table
CREATE TABLE IF NOT EXISTS resolution_ideas (
    id TEXT PRIMARY KEY,
    issue_id TEXT REFERENCES common_issues(id) ON DELETE CASCADE,
    idea_text TEXT NOT NULL,
    proposer_name TEXT NOT NULL,
    leader_user_id TEXT,
    leader_name TEXT,
    status TEXT NOT NULL, -- PROPOSED, ASSIGNED, COMPLETED
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Seed standard locations for testing
INSERT INTO locations (id, facility_name, floor, area_name, equipment_name) VALUES
('LOC-001', 'HQ Main Office', '4F', 'Workplace Area A', 'Main Copier/Scanner'),
('LOC-002', 'HQ Main Office', '2F', 'Conference Room Alpha', 'Projector System'),
('LOC-003', 'Osaka Branch Office', '1F', 'Cafeteria Lounge', 'Vending Machine C'),
('LOC-004', 'Yokohama Factory', '3F', 'Inspection Line 2', 'HVAC Control Panel B'),
('LOC-005', 'HQ Main Office', 'B1F', 'Parking Lot', 'EV Charger Station 1')
ON CONFLICT (id) DO NOTHING;
