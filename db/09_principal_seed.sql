-- ISPNet Control Architect - principal-grade demo data

-- Governance assets
INSERT INTO governance.data_asset(schema_name, object_name, object_type, owner_role, business_term, classification, description)
VALUES
('crm','customer','table','operator','Абонент','personal_data','Карточка абонента: ФИО, контакты, адрес обслуживания.'),
('crm','contract','table','operator','Договор','confidential','Договор на оказание услуг связи.'),
('billing','invoice','table','operator','Счет','confidential','Начисления за расчетный период.'),
('billing','payment','table','operator','Платеж','confidential','Факт оплаты счета абонентом.'),
('support','ticket','table','operator','Обращение','internal','Заявка или инцидент абонента.'),
('noc','network_node','table','engineer','Сетевой узел','internal','Узел доступа, агрегации или ядра сети.'),
('audit','audit_log','table','admin','Журнал аудита','secret','Неизменяемая история действий с критичными объектами.')
ON CONFLICT (schema_name, object_name, object_type) DO NOTHING;

INSERT INTO governance.data_column_classification(data_asset_id, column_name, classification, masking_rule, is_key, is_nullable, description)
SELECT da.data_asset_id, x.column_name, x.classification::governance.data_classification, x.masking_rule, x.is_key, x.is_nullable, x.description
FROM governance.data_asset da
JOIN (VALUES
('crm','customer','customer_id','internal',NULL,true,false,'Технический идентификатор абонента.'),
('crm','customer','full_name','personal_data','show initials only',false,false,'ФИО физического лица или название клиента.'),
('crm','customer','phone','personal_data','mask middle digits',false,true,'Контактный телефон абонента.'),
('crm','customer','email','personal_data','mask local part',false,true,'Электронная почта абонента.'),
('crm','customer','address','personal_data','hide by default',false,true,'Адрес подключения/обслуживания.'),
('audit','audit_log','actor_user_id','confidential',NULL,false,true,'Пользователь, выполнивший действие.'),
('audit','audit_log','new_data','secret','admin only',false,true,'Снимок данных после изменения.')
) AS x(schema_name, object_name, column_name, classification, masking_rule, is_key, is_nullable, description)
  ON da.schema_name=x.schema_name AND da.object_name=x.object_name
ON CONFLICT (data_asset_id, column_name) DO NOTHING;

INSERT INTO governance.retention_policy(data_asset_id, policy_code, retention_days, retention_action, legal_basis)
SELECT da.data_asset_id, x.policy_code, x.retention_days, x.retention_action::governance.retention_action, x.legal_basis
FROM governance.data_asset da
JOIN (VALUES
('crm','customer','RET_CUSTOMER_5Y',1825,'archive','Договорные отношения и последующее урегулирование претензий.'),
('billing','invoice','RET_INVOICE_5Y',1825,'archive','Финансовая отчетность и сверка платежей.'),
('audit','audit_log','RET_AUDIT_1Y',365,'keep','Контроль действий пользователей и расследование инцидентов.'),
('support','ticket','RET_TICKET_3Y',1095,'archive','История обслуживания и подтверждение SLA.')
) AS x(schema_name, object_name, policy_code, retention_days, retention_action, legal_basis)
  ON da.schema_name=x.schema_name AND da.object_name=x.object_name
ON CONFLICT (policy_code) DO NOTHING;

-- Risk register and controls
INSERT INTO risk.risk_register(risk_code, title, asset, threat, vulnerability, impact, likelihood, status, mitigation, owner_role)
VALUES
('RISK-001','Несанкционированный просмотр чужих счетов в личном кабинете','billing.invoice','BOLA / IDOR','Отсутствие проверки связи user-customer','high','medium','mitigated','Endpoint portal проверяет customer_user_link и не принимает customer_id из клиента.','admin'),
('RISK-002','SQL-инъекция в фильтрах отчетов','backend api','Injection','Динамическая склейка SQL строк','critical','low','mitigated','Использовать SQLAlchemy/text bind parameters, запрет f-string SQL в review checklist.','admin'),
('RISK-003','Потеря истории изменений','audit.audit_log','Insider tampering','Отсутствие централизованного аудита','high','medium','mitigated','Триггеры БД и application audit пишут в append-only журнал.','admin'),
('RISK-004','Ошибочное подключение абонента к занятому порту','noc.device_port','Data integrity failure','Нет ограничения занятости порта','medium','medium','mitigated','Уникальные активные связи и provisioning review перед включением.','engineer'),
('RISK-005','Срыв SLA из-за отсутствия приоритизации','support.ticket','Operational delay','Нет вычисления SLA риска','medium','high','mitigated','SLA control tower сортирует очередь по risk score.','operator')
ON CONFLICT (risk_code) DO NOTHING;

INSERT INTO risk.security_control(control_code, source, title, implementation_status, evidence_location, description)
VALUES
('ASVS-2.1','OWASP ASVS','Authentication controls','partial','backend/app/api/routes/auth.py','JWT, refresh rotation and login attempts are represented in backend and DB.'),
('ASVS-4.1','OWASP ASVS','Access control design','implemented','backend/app/api/deps/auth.py','RBAC depends enforce endpoint-level role checks.'),
('ASVS-5.3','OWASP ASVS','Injection prevention','implemented','backend/app/api/routes/*.py','ORM and parameterized SQL are used for database access.'),
('ASVS-7.1','OWASP ASVS','Logging and audit','implemented','audit.audit_log, app/utils/audit.py','Critical mutations are written to audit log.'),
('SSDF-PO','NIST SSDF','Prepare organization','partial','docs/QUALITY_GATE.md','Security practices are documented as quality gates.'),
('SSDF-RV','NIST SSDF','Review and respond','partial','docs/TEST_PLAN.md','Tests and review checklist are defined for release readiness.')
ON CONFLICT (control_code) DO NOTHING;

INSERT INTO risk.risk_control_link(risk_id, control_id)
SELECT r.risk_id, c.control_id
FROM risk.risk_register r
JOIN risk.security_control c ON
  (r.risk_code='RISK-001' AND c.control_code='ASVS-4.1') OR
  (r.risk_code='RISK-002' AND c.control_code='ASVS-5.3') OR
  (r.risk_code='RISK-003' AND c.control_code='ASVS-7.1') OR
  (r.risk_code='RISK-004' AND c.control_code='SSDF-RV') OR
  (r.risk_code='RISK-005' AND c.control_code='SSDF-RV')
ON CONFLICT DO NOTHING;

-- QA gates
INSERT INTO qa.quality_gate(gate_code, gate_name, layer, command, expected_result, status, evidence_path, notes)
VALUES
('QG-001','PostgreSQL schema apply','database','./scripts/apply_db.sh','All SQL scripts pass with ON_ERROR_STOP=1','not_run','docs/evidence/db_apply.txt','Run locally because Docker is required.'),
('QG-002','Backend static compile','backend','make backend-static','Python modules compile successfully','passed','docs/LOG_SENIOR_BUILD.md','Validated in artifact build.'),
('QG-003','Backend contract tests','backend','make test','Security contract tests pass','not_run','docs/evidence/backend_tests.txt','Run locally after DB is up.'),
('QG-004','Frontend production build','frontend','cd frontend && npm install && npm run build','Next.js build succeeds','not_run','docs/evidence/frontend_build.txt','Run locally with node/npm.'),
('QG-005','ASVS traceability review','security','manual review docs/SECURITY_CONTROL_TRACEABILITY.md','Controls have evidence links','warning','docs/SECURITY_CONTROL_TRACEABILITY.md','Requires final screenshots.'),
('QG-006','RPZ screenshot completion','docs','manual review docs/screenshots','All placeholder screenshots replaced','warning','docs/SCREENSHOT_PLAN.md','Requires local browser run.')
ON CONFLICT (gate_code) DO NOTHING;

-- Runbooks
INSERT INTO sre.runbook(runbook_code, title, severity, trigger_condition, diagnostic_query, recovery_steps, owner_role)
VALUES
('RB-DB_APPLY_FAIL','SQL schema application fails','major','psql exits non-zero during ./scripts/apply_db.sh','SELECT * FROM qa.v_release_readiness;','Check failing script number, rerun with ON_ERROR_STOP=1, fix DDL order or missing dependency, commit DB log.','admin'),
('RB-SLA_BREACH','Ticket SLA breach or high risk','major','support.v_sla_control_tower contains critical_attention','SELECT * FROM support.v_sla_control_tower WHERE queue_status=''critical_attention'';','Assign engineer, update ticket event, notify customer, open postmortem if breach confirmed.','operator'),
('RB-OUTBOX_BACKLOG','Outbox events are pending too long','minor','notification.outbox_event has old pending/failed rows','SELECT status, count(*) FROM notification.outbox_event GROUP BY status;','Restart worker, inspect failed payload, mark poison event with manual review.','admin'),
('RB-NODE_OUTAGE','Access node outage affects customers','critical','noc outage registered or node status down','SELECT * FROM noc.v_customer_impact_map ORDER BY affected_customers DESC;','Identify node, list customers, create public incident, assign field engineer, update SLA tickets.','engineer')
ON CONFLICT (runbook_code) DO NOTHING;
