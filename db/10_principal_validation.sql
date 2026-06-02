-- Principal validation pack for defence/demo
\echo '== DBNS_884/domain naming audit =='
SELECT table_naming_status, count(*) FROM governance.v_dbns884_audit GROUP BY table_naming_status ORDER BY table_naming_status;
\echo '== Data catalog =='
SELECT schema_name, object_name, classification, policy_code FROM governance.v_data_catalog ORDER BY schema_name, object_name;
\echo '== Risk matrix =='
SELECT risk_code, impact, likelihood, status, control_code, implementation_status FROM risk.v_risk_control_matrix ORDER BY risk_code;
\echo '== Release readiness =='
SELECT * FROM qa.v_release_readiness;
\echo '== SLA tower =='
SELECT ticket_no, priority, status, sla_risk_score, queue_status FROM support.v_sla_control_tower ORDER BY sla_risk_score DESC;
\echo '== Customer impact map =='
SELECT node_name, affected_connections, affected_customers, open_tickets FROM noc.v_customer_impact_map ORDER BY affected_customers DESC;
\echo '== Principal dashboard =='
SELECT * FROM analytics.v_principal_dashboard ORDER BY metric;
