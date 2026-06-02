-- Validation script: returns must be non-empty and without exceptions.
SELECT 'schemas' AS check_name, string_agg(schema_name, ', ' ORDER BY schema_name) AS result
FROM information_schema.schemata
WHERE schema_name IN ('auth','crm','billing','support','noc','audit','notification','reporting','ops','integration','sc_ispn');

SELECT 'base_tables' AS check_name, COUNT(*)::text AS result
FROM information_schema.tables
WHERE table_schema IN ('auth','crm','billing','support','noc','audit','notification','ops') AND table_type='BASE TABLE';

SELECT 'foreign_keys' AS check_name, COUNT(*)::text AS result
FROM information_schema.table_constraints
WHERE constraint_type='FOREIGN KEY' AND table_schema IN ('auth','crm','billing','support','noc','audit','notification','ops');

SELECT 'dashboard_kpi' AS check_name, row_to_json(t)::text AS result FROM reporting.v_dashboard_kpi t;
SELECT 'role_permission_matrix' AS check_name, COUNT(*)::text AS result FROM auth.v_role_permission_matrix;
SELECT 'dbns_views' AS check_name, COUNT(*)::text AS result FROM information_schema.views WHERE table_schema='sc_ispn';
