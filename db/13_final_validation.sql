-- Финальная проверка наполнения и демонстрационного контура ISPNet Control.
-- Запуск: docker exec -i ispnet_pg psql -U isp -d ispnet < db/13_final_validation.sql

SELECT 'customers' AS object_name, COUNT(*) AS cnt FROM crm.customer
UNION ALL SELECT 'contracts', COUNT(*) FROM crm.contract
UNION ALL SELECT 'accounts', COUNT(*) FROM billing.account
UNION ALL SELECT 'tariffs', COUNT(*) FROM billing.tariff
UNION ALL SELECT 'invoices', COUNT(*) FROM billing.invoice
UNION ALL SELECT 'payments', COUNT(*) FROM billing.payment
UNION ALL SELECT 'tickets', COUNT(*) FROM support.ticket
UNION ALL SELECT 'leads', COUNT(*) FROM crm.lead_request
UNION ALL SELECT 'network_nodes', COUNT(*) FROM noc.network_node
UNION ALL SELECT 'audit_log', COUNT(*) FROM audit.audit_log;

SELECT * FROM reporting.v_public_funnel;
SELECT * FROM reporting.v_demo_dataset_volume;
SELECT * FROM reporting.v_dashboard_kpi;
SELECT * FROM reporting.v_security_posture;
SELECT * FROM auth.v_role_permission_matrix ORDER BY role_code, permission_code LIMIT 30;
