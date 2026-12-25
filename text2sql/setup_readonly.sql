-- Run as Postgres superuser on your Day 3 database before connecting the LLM.
CREATE ROLE ai_readonly WITH LOGIN PASSWORD 'change_me_readonly_pw';

GRANT CONNECT ON DATABASE bootcamp TO ai_readonly;
GRANT USAGE ON SCHEMA public TO ai_readonly;

-- Allow SELECT only on the approved Day 3 tables (replace with your exact table names)
GRANT SELECT ON TABLE tickets, customers, orders TO ai_readonly;

-- Explicitly revoke write privileges
REVOKE CREATE ON SCHEMA public FROM ai_readonly;
REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON ALL TABLES IN SCHEMA public FROM ai_readonly;

-- Ensure future tables aren't auto-readable unless explicitly granted
ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE ALL ON TABLES FROM ai_readonly;
