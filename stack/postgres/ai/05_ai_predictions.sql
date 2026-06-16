-- MSPR 2 MECHA - Stockage des prédictions IA
-- Objectif :
-- Créer une table PostgreSQL permettant de stocker les prédictions produites
-- par le module IA de maintenance prédictive.

CREATE TABLE IF NOT EXISTS ai_predictions (
    prediction_id BIGSERIAL PRIMARY KEY,

    prediction_ts TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    plant_code TEXT NOT NULL,
    line_code TEXT NOT NULL,
    machine_code TEXT NOT NULL,

    model_name TEXT NOT NULL,
    model_version TEXT NOT NULL,

    risk_score NUMERIC(6, 4) NOT NULL CHECK (risk_score >= 0 AND risk_score <= 1),
    risk_level TEXT NOT NULL CHECK (risk_level IN ('normal', 'warning', 'critical')),
    failure_next_24h BOOLEAN NOT NULL,

    main_factors JSONB NOT NULL DEFAULT '[]'::jsonb,
    recommendation TEXT NOT NULL,

    source_request JSONB NOT NULL DEFAULT '{}'::jsonb,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ai_predictions_ts
ON ai_predictions (prediction_ts DESC);

CREATE INDEX IF NOT EXISTS idx_ai_predictions_machine
ON ai_predictions (plant_code, line_code, machine_code, prediction_ts DESC);

CREATE INDEX IF NOT EXISTS idx_ai_predictions_risk_level
ON ai_predictions (risk_level, prediction_ts DESC);

CREATE INDEX IF NOT EXISTS idx_ai_predictions_failure
ON ai_predictions (failure_next_24h, prediction_ts DESC);

-- Vue : dernière prédiction connue pour chaque machine.
CREATE OR REPLACE VIEW v_ai_latest_predictions AS
SELECT DISTINCT ON (plant_code, line_code, machine_code)
    prediction_id,
    prediction_ts,
    plant_code,
    line_code,
    machine_code,
    model_name,
    model_version,
    risk_score,
    risk_level,
    failure_next_24h,
    main_factors,
    recommendation,
    created_at,
    source_request,
    NULLIF(source_request #>> '{_hybrid_engine_details,failure_probability}', '')::DOUBLE PRECISION AS failure_probability,
    NULLIF(source_request #>> '{_hybrid_engine_details,anomaly_score}', '')::DOUBLE PRECISION AS anomaly_score,
    NULLIF(source_request #>> '{_hybrid_engine_details,degradation_index}', '')::DOUBLE PRECISION AS degradation_index,
    source_request #>> '{_hybrid_engine_details,engine_mode}' AS engine_mode
FROM ai_predictions
ORDER BY plant_code, line_code, machine_code, prediction_ts DESC;

-- Vue : prédictions critiques ou à risque.
CREATE OR REPLACE VIEW v_ai_risky_predictions AS
SELECT
    prediction_id,
    prediction_ts,
    plant_code,
    line_code,
    machine_code,
    model_name,
    model_version,
    risk_score,
    risk_level,
    failure_next_24h,
    main_factors,
    recommendation,
    created_at,
    source_request,
    NULLIF(source_request #>> '{_hybrid_engine_details,failure_probability}', '')::DOUBLE PRECISION AS failure_probability,
    NULLIF(source_request #>> '{_hybrid_engine_details,anomaly_score}', '')::DOUBLE PRECISION AS anomaly_score,
    NULLIF(source_request #>> '{_hybrid_engine_details,degradation_index}', '')::DOUBLE PRECISION AS degradation_index,
    source_request #>> '{_hybrid_engine_details,engine_mode}' AS engine_mode
FROM ai_predictions
WHERE risk_level IN ('warning', 'critical')
   OR failure_next_24h = TRUE
ORDER BY prediction_ts DESC;

-- Vue : synthèse par usine et niveau de risque.
CREATE OR REPLACE VIEW v_ai_risk_summary_by_plant AS
SELECT
    plant_code,
    risk_level,
    COUNT(*) AS prediction_count,
    ROUND(AVG(risk_score), 4) AS avg_risk_score,
    MAX(prediction_ts) AS last_prediction_ts
FROM ai_predictions
GROUP BY plant_code, risk_level
ORDER BY plant_code, risk_level;

-- Vue : machines les plus souvent critiques.
CREATE OR REPLACE VIEW v_ai_top_critical_machines AS
SELECT
    plant_code,
    line_code,
    machine_code,
    COUNT(*) AS critical_count,
    ROUND(AVG(risk_score), 4) AS avg_critical_score,
    MAX(prediction_ts) AS last_critical_prediction_ts
FROM ai_predictions
WHERE risk_level = 'critical'
GROUP BY plant_code, line_code, machine_code
ORDER BY critical_count DESC, avg_critical_score DESC;