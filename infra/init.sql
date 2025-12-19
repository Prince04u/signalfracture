-- SIGNALFRACTURE PostgreSQL Database Initialization
-- This script creates all necessary tables, indexes, and initial data for the SIGNALFRACTURE system

-- Enable necessary extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";

-- Create custom types
DO $$ BEGIN
    CREATE TYPE signal_fracture_severity AS ENUM ('minor', 'moderate', 'major', 'catastrophic');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE simulation_status AS ENUM ('running', 'paused', 'completed', 'failed');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

DO $$ BEGIN
    CREATE TYPE event_type AS ENUM (
        'semantic_drift',
        'meaning_erosion',
        'interpretation_failure',
        'complete_collapse',
        'signal_emission',
        'signal_reception',
        'bias_activation',
        'schema_adaptation'
    );
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Emitters table
CREATE TABLE IF NOT EXISTS emitters (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    expressiveness DECIMAL(3,2) NOT NULL CHECK (expressiveness >= 0 AND expressiveness <= 1),
    bias_sensitivity DECIMAL(3,2) NOT NULL CHECK (bias_sensitivity >= 0 AND bias_sensitivity <= 1),
    contextual_awareness DECIMAL(3,2) NOT NULL CHECK (contextual_awareness >= 0 AND contextual_awareness <= 1),
    intent_clarity DECIMAL(3,2) NOT NULL CHECK (intent_clarity >= 0 AND intent_clarity <= 1),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Receivers table
CREATE TABLE IF NOT EXISTS receivers (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    openness DECIMAL(3,2) NOT NULL CHECK (openness >= 0 AND openness <= 1),
    bias_sensitivity DECIMAL(3,2) NOT NULL CHECK (bias_sensitivity >= 0 AND bias_sensitivity <= 1),
    interpretation_depth DECIMAL(3,2) NOT NULL CHECK (interpretation_depth >= 0 AND interpretation_depth <= 1),
    trust_threshold DECIMAL(3,2) NOT NULL CHECK (trust_threshold >= 0 AND trust_threshold <= 1),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Signals table
CREATE TABLE IF NOT EXISTS signals (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    emitter_id INTEGER NOT NULL REFERENCES emitters(id) ON DELETE CASCADE,
    intent DECIMAL(3,2) NOT NULL CHECK (intent >= 0 AND intent <= 1),
    ambiguity DECIMAL(3,2) NOT NULL CHECK (ambiguity >= 0 AND ambiguity <= 1),
    compression DECIMAL(3,2) NOT NULL CHECK (compression >= 0 AND compression <= 1),
    distortion DECIMAL(3,2) NOT NULL CHECK (distortion >= 0 AND distortion <= 1),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(name, emitter_id)
);

-- Scenarios table
CREATE TABLE IF NOT EXISTS scenarios (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    description TEXT,
    emitter_ids INTEGER[] NOT NULL DEFAULT '{}',
    receiver_ids INTEGER[] NOT NULL DEFAULT '{}',
    signal_ids INTEGER[] NOT NULL DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Simulations table
CREATE TABLE IF NOT EXISTS simulations (
    id SERIAL PRIMARY KEY,
    scenario_id INTEGER NOT NULL REFERENCES scenarios(id) ON DELETE CASCADE,
    status simulation_status NOT NULL DEFAULT 'running',
    current_step INTEGER NOT NULL DEFAULT 0,
    total_steps INTEGER NOT NULL DEFAULT 100,
    start_time TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    end_time TIMESTAMP WITH TIME ZONE NULL,
    progress_percentage DECIMAL(5,2) NOT NULL DEFAULT 0.00 CHECK (progress_percentage >= 0 AND progress_percentage <= 100),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Simulation steps table (for detailed state tracking)
CREATE TABLE IF NOT EXISTS simulation_steps (
    id SERIAL PRIMARY KEY,
    simulation_id INTEGER NOT NULL REFERENCES simulations(id) ON DELETE CASCADE,
    step_number INTEGER NOT NULL,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    state_data JSONB NOT NULL,
    metrics JSONB NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(simulation_id, step_number)
);

-- Events table (for tracking all simulation events)
CREATE TABLE IF NOT EXISTS events (
    id SERIAL PRIMARY KEY,
    simulation_id INTEGER NOT NULL REFERENCES simulations(id) ON DELETE CASCADE,
    step_number INTEGER NOT NULL,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    event_type event_type NOT NULL,
    severity signal_fracture_severity NOT NULL,
    description TEXT NOT NULL,
    entity_type VARCHAR(50) NOT NULL, -- 'emitter', 'receiver', 'signal'
    entity_id INTEGER NOT NULL,
    impact DECIMAL(3,2) NOT NULL CHECK (impact >= 0 AND impact <= 1),
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Analytics snapshots table
CREATE TABLE IF NOT EXISTS analytics_snapshots (
    id SERIAL PRIMARY KEY,
    simulation_id INTEGER NOT NULL REFERENCES simulations(id) ON DELETE CASCADE,
    step_number INTEGER NOT NULL,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    misalignment_index DECIMAL(5,4) NOT NULL,
    semantic_entropy DECIMAL(5,4) NOT NULL,
    fracture_depth DECIMAL(5,4) NOT NULL,
    alignment_half_life DECIMAL(7,2) NOT NULL,
    total_events INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(simulation_id, step_number)
);

-- SFL scripts table
CREATE TABLE IF NOT EXISTS sfl_scripts (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    source_code TEXT NOT NULL,
    compiled_scenario JSONB,
    is_valid BOOLEAN NOT NULL DEFAULT FALSE,
    validation_errors JSONB DEFAULT '[]',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Cache table for performance
CREATE TABLE IF NOT EXISTS cache (
    key VARCHAR(255) PRIMARY KEY,
    value JSONB NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_emitters_name ON emitters(name);
CREATE INDEX IF NOT EXISTS idx_receivers_name ON receivers(name);
CREATE INDEX IF NOT EXISTS idx_signals_emitter_id ON signals(emitter_id);
CREATE INDEX IF NOT EXISTS idx_signals_name ON signals(name);
CREATE INDEX IF NOT EXISTS idx_scenarios_name ON scenarios(name);
CREATE INDEX IF NOT EXISTS idx_simulations_scenario_id ON simulations(scenario_id);
CREATE INDEX IF NOT EXISTS idx_simulations_status ON simulations(status);
CREATE INDEX IF NOT EXISTS idx_simulation_steps_simulation_id ON simulation_steps(simulation_id);
CREATE INDEX IF NOT EXISTS idx_simulation_steps_step_number ON simulation_steps(simulation_id, step_number);
CREATE INDEX IF NOT EXISTS idx_events_simulation_id ON events(simulation_id);
CREATE INDEX IF NOT EXISTS idx_events_step_number ON events(simulation_id, step_number);
CREATE INDEX IF NOT EXISTS idx_events_event_type ON events(event_type);
CREATE INDEX IF NOT EXISTS idx_analytics_snapshots_simulation_id ON analytics_snapshots(simulation_id);
CREATE INDEX IF NOT EXISTS idx_sfl_scripts_name ON sfl_scripts(name);
CREATE INDEX IF NOT EXISTS idx_cache_expires_at ON cache(expires_at);

-- Partial indexes for common queries
CREATE INDEX IF NOT EXISTS idx_simulations_running ON simulations(id) WHERE status = 'running';
CREATE INDEX IF NOT EXISTS idx_events_recent ON events(timestamp DESC) WHERE timestamp > CURRENT_TIMESTAMP - INTERVAL '1 hour';
CREATE INDEX IF NOT EXISTS idx_cache_valid ON cache(key) WHERE expires_at > CURRENT_TIMESTAMP;

-- Triggers for updated_at timestamps
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_emitters_updated_at BEFORE UPDATE ON emitters FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_receivers_updated_at BEFORE UPDATE ON receivers FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_signals_updated_at BEFORE UPDATE ON signals FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_scenarios_updated_at BEFORE UPDATE ON scenarios FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_simulations_updated_at BEFORE UPDATE ON simulations FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_sfl_scripts_updated_at BEFORE UPDATE ON sfl_scripts FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Insert sample data for testing
INSERT INTO emitters (name, expressiveness, bias_sensitivity, contextual_awareness, intent_clarity) VALUES
('Emitter_Alpha', 0.85, 0.25, 0.90, 0.95),
('Emitter_Beta', 0.60, 0.45, 0.70, 0.80),
('Emitter_Gamma', 0.75, 0.35, 0.80, 0.85)
ON CONFLICT (name) DO NOTHING;

INSERT INTO receivers (name, openness, bias_sensitivity, interpretation_depth, trust_threshold) VALUES
('Receiver_1', 0.70, 0.30, 0.80, 0.60),
('Receiver_2', 0.55, 0.50, 0.60, 0.75),
('Receiver_3', 0.80, 0.20, 0.90, 0.45)
ON CONFLICT (name) DO NOTHING;

-- Insert signals for existing emitters
INSERT INTO signals (name, emitter_id, intent, ambiguity, compression, distortion)
SELECT
    'Signal_' || e.name || '_' || generate_series(1, 2),
    e.id,
    0.7 + random() * 0.3,
    random() * 0.4,
    random() * 0.3,
    random() * 0.2
FROM emitters e
CROSS JOIN generate_series(1, 2)
ON CONFLICT (name, emitter_id) DO NOTHING;

-- Create a sample scenario
INSERT INTO scenarios (name, description, emitter_ids, receiver_ids, signal_ids) VALUES
('Sample_Scenario', 'A comprehensive test scenario demonstrating SIGNALFRACTURE capabilities',
 ARRAY(SELECT id FROM emitters),
 ARRAY(SELECT id FROM receivers),
 ARRAY(SELECT id FROM signals))
ON CONFLICT (name) DO NOTHING;

-- Create views for common queries
CREATE OR REPLACE VIEW simulation_summary AS
SELECT
    s.id,
    s.scenario_id,
    sc.name as scenario_name,
    s.status,
    s.current_step,
    s.total_steps,
    s.progress_percentage,
    s.start_time,
    s.end_time,
    EXTRACT(EPOCH FROM (COALESCE(s.end_time, CURRENT_TIMESTAMP) - s.start_time)) as duration_seconds,
    COUNT(e.id) as total_events
FROM simulations s
LEFT JOIN scenarios sc ON s.scenario_id = sc.id
LEFT JOIN events e ON s.id = e.simulation_id
GROUP BY s.id, s.scenario_id, sc.name, s.status, s.current_step, s.total_steps,
         s.progress_percentage, s.start_time, s.end_time;

CREATE OR REPLACE VIEW signal_interactions AS
SELECT
    sig.id as signal_id,
    sig.name as signal_name,
    e.name as emitter_name,
    COUNT(DISTINCT ev.id) as total_interactions,
    AVG(CASE WHEN ev.event_type = 'signal_reception' THEN ev.impact END) as avg_reception_impact,
    MAX(CASE WHEN ev.event_type = 'interpretation_failure' THEN ev.timestamp END) as last_failure
FROM signals sig
JOIN emitters e ON sig.emitter_id = e.id
LEFT JOIN events ev ON ev.entity_type = 'signal' AND ev.entity_id = sig.id
GROUP BY sig.id, sig.name, e.name;

-- Function to clean expired cache entries
CREATE OR REPLACE FUNCTION clean_expired_cache()
RETURNS INTEGER AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM cache WHERE expires_at <= CURRENT_TIMESTAMP;
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$ LANGUAGE plpgsql;

-- Function to get simulation metrics
CREATE OR REPLACE FUNCTION get_simulation_metrics(sim_id INTEGER)
RETURNS TABLE (
    misalignment_index DECIMAL,
    semantic_entropy DECIMAL,
    fracture_depth DECIMAL,
    alignment_half_life DECIMAL,
    total_events BIGINT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        COALESCE(AVG(an.misalignment_index), 0),
        COALESCE(AVG(an.semantic_entropy), 0),
        COALESCE(AVG(an.fracture_depth), 0),
        COALESCE(AVG(an.alignment_half_life), 0),
        COUNT(ev.id)
    FROM analytics_snapshots an
    LEFT JOIN events ev ON an.simulation_id = ev.simulation_id
    WHERE an.simulation_id = sim_id;
END;
$$ LANGUAGE plpgsql;

-- Comments for documentation
COMMENT ON TABLE emitters IS 'Signal emitters with communication characteristics';
COMMENT ON TABLE receivers IS 'Signal receivers with interpretation characteristics';
COMMENT ON TABLE signals IS 'Signals with transmission properties';
COMMENT ON TABLE scenarios IS 'Simulation scenario configurations';
COMMENT ON TABLE simulations IS 'Running and completed simulations';
COMMENT ON TABLE simulation_steps IS 'Detailed state snapshots for each simulation step';
COMMENT ON TABLE events IS 'All events occurring during simulations';
COMMENT ON TABLE analytics_snapshots IS 'Pre-computed analytics data for performance';
COMMENT ON TABLE sfl_scripts IS 'Stored SFL domain-specific language scripts';
COMMENT ON TABLE cache IS 'Performance cache for frequently accessed data';

-- Grant permissions (adjust as needed for your security requirements)
-- GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO signalfracture_app;
-- GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO signalfracture_app;
