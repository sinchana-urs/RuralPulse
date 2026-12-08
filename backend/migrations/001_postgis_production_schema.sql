-- RuralPulse Production Database Schema (PostgreSQL 16 + PostGIS 3.4)
-- Migration 001: Statewide 31 Districts / 240 Taluks / 30,771 LGD Villages

CREATE EXTENSION IF NOT EXISTS postgis;

-- 1. Seven-Role RBAC User Registry
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL, -- bcrypt ($2b$12$...) or Argon2id
    full_name VARCHAR(255) NOT NULL,
    role VARCHAR(64) NOT NULL CHECK (
        role IN (
            'STATE_ADMIN',
            'STATE_HEALTH_OFFICER',
            'DHO',
            'THO',
            'PHC_MO',
            'MMU_COORDINATOR',
            'SYS_ADMIN'
        )
    ),
    district_code INTEGER NULL,
    taluk_code INTEGER NULL,
    facility_id VARCHAR(64) NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    failed_login_attempts INTEGER NOT NULL DEFAULT 0,
    last_login_at TIMESTAMP WITHOUT TIME ZONE NULL,
    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT NOW()
);

-- 2. JWT Token Revocation Registry
CREATE TABLE IF NOT EXISTS revoked_tokens (
    jti VARCHAR(64) PRIMARY KEY,
    user_email VARCHAR(255) NOT NULL,
    revoked_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMP WITHOUT TIME ZONE NULL
);

-- 3. LGD Master Spatial Table (30,771 Karnataka Settlements)
CREATE TABLE IF NOT EXISTS lgd_villages (
    village_code INTEGER PRIMARY KEY,
    village_name VARCHAR(255) NOT NULL,
    state_code INTEGER NOT NULL DEFAULT 29,
    state_name VARCHAR(64) NOT NULL DEFAULT 'Karnataka',
    district_code INTEGER NOT NULL,
    district_name VARCHAR(128) NOT NULL,
    taluk_code INTEGER NOT NULL,
    taluk_name VARCHAR(128) NOT NULL,
    gram_panchayat_code INTEGER NULL,
    gram_panchayat_name VARCHAR(255) NULL,
    latitude DOUBLE PRECISION NULL,
    longitude DOUBLE PRECISION NULL,
    geom GEOGRAPHY(POINT, 4326) GENERATED ALWAYS AS (
        CASE WHEN latitude IS NOT NULL AND longitude IS NOT NULL
        THEN ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)::geography
        ELSE NULL END
    ) STORED,
    coordinate_precision VARCHAR(128) NULL,
    source VARCHAR(255) NULL,
    source_url VARCHAR(512) NULL,
    retrieval_date VARCHAR(64) NULL,
    record_status VARCHAR(32) DEFAULT 'ACTIVE'
);

CREATE INDEX IF NOT EXISTS idx_lgd_geom ON lgd_villages USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_lgd_dist_taluk ON lgd_villages (district_code, taluk_code);

-- 4. Health Facilities Spatial Table
CREATE TABLE IF NOT EXISTS health_facilities (
    facility_id VARCHAR(64) PRIMARY KEY,
    facility_name VARCHAR(255) NOT NULL,
    facility_type VARCHAR(64) NOT NULL,
    sub_centre_or_phc_or_chc VARCHAR(32) NULL,
    district_code INTEGER NOT NULL,
    taluk_code INTEGER NOT NULL,
    village_code INTEGER NULL REFERENCES lgd_villages(village_code),
    latitude DOUBLE PRECISION NULL,
    longitude DOUBLE PRECISION NULL,
    geom GEOGRAPHY(POINT, 4326) GENERATED ALWAYS AS (
        CASE WHEN latitude IS NOT NULL AND longitude IS NOT NULL
        THEN ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)::geography
        ELSE NULL END
    ) STORED,
    beds INTEGER DEFAULT 0,
    doctors_sanctioned INTEGER DEFAULT 0,
    doctors_in_position INTEGER DEFAULT 0,
    nurses_sanctioned INTEGER DEFAULT 0,
    nurses_in_position INTEGER DEFAULT 0,
    anm_available INTEGER DEFAULT 0,
    facility_status VARCHAR(64) DEFAULT 'FUNCTIONAL',
    source VARCHAR(255) NULL,
    source_date VARCHAR(64) NULL,
    source_url VARCHAR(512) NULL
);

CREATE INDEX IF NOT EXISTS idx_fac_geom ON health_facilities USING GIST (geom);

-- 5. Append-Only Cryptographic Audit Ledger Protection
CREATE TABLE IF NOT EXISTS audit_logs (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT NOW(),
    user_id VARCHAR(255) NOT NULL,
    user_role VARCHAR(64) NOT NULL,
    action VARCHAR(128) NOT NULL,
    resource VARCHAR(255) NOT NULL,
    target_record VARCHAR(255) NULL,
    outcome VARCHAR(32) DEFAULT 'SUCCESS',
    previous_values_json TEXT NULL,
    new_values_json TEXT NULL,
    details_json TEXT NULL,
    ip_address VARCHAR(64) NULL,
    request_method VARCHAR(16) NULL,
    request_path VARCHAR(512) NULL,
    prev_hash VARCHAR(128) NULL,
    log_hash VARCHAR(128) NOT NULL
);

CREATE OR REPLACE FUNCTION prevent_audit_modification()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'Audit ledger records are immutable and cannot be updated or deleted.';
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_audit_immutable ON audit_logs;
CREATE TRIGGER trg_audit_immutable
BEFORE UPDATE OR DELETE ON audit_logs
FOR EACH ROW EXECUTE FUNCTION prevent_audit_modification();
