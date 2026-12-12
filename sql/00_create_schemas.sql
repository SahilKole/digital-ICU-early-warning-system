-- FILE: sql/00_create_schemas.sql
-- PURPOSE: Create schemas for raw, processed, and feature data

-- Drop schemas if they exist to start fresh
DROP SCHEMA IF EXISTS raw_data CASCADE;
DROP SCHEMA IF EXISTS processed_data CASCADE;
DROP SCHEMA IF EXISTS features CASCADE;

-- Create schema for original MIMIC-IV and eICU data
CREATE SCHEMA raw_data;
COMMENT ON SCHEMA raw_data IS 'Schema for original MIMIC-IV and eICU data';

-- Create schema for cleaned, standardized data
CREATE SCHEMA processed_data;
COMMENT ON SCHEMA processed_data IS 'Schema for cleaned, standardized data';

-- Create schema for engineered features and labels
CREATE SCHEMA features;
COMMENT ON SCHEMA features IS 'Schema for engineered features and labels';
