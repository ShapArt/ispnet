-- ISPNet Control Senior - seed for enterprise extensions

INSERT INTO auth.permission(code, description, domain) VALUES
  ('crm.customer.read', 'Просмотр карточек абонентов', 'crm'),
  ('crm.customer.write', 'Создание и изменение карточек абонентов', 'crm'),
  ('billing.invoice.read', 'Просмотр счетов и финансовых начислений', 'billing'),
  ('billing.payment.write', 'Регистрация платежей и корректировок', 'billing'),
  ('support.ticket.read', 'Просмотр обращений и SLA-очереди', 'support'),
  ('support.ticket.write', 'Создание, назначение и изменение обращений', 'support'),
  ('noc.node.read', 'Просмотр узлов сети, портов и топологии', 'noc'),
  ('noc.node.write', 'Изменение состояния узлов, портов и аварий', 'noc'),
  ('ops.change.read', 'Просмотр заявок на изменение', 'ops'),
  ('ops.change.write', 'Создание и согласование заявок на изменение', 'ops'),
  ('audit.read', 'Просмотр журнала аудита', 'security'),
  ('security.manage', 'Управление ролями, разрешениями и пользователями', 'security')
ON CONFLICT (code) DO UPDATE SET description=EXCLUDED.description, domain=EXCLUDED.domain;

INSERT INTO auth.role_permission(role_id, permission_id)
SELECT r.role_id, p.permission_id
FROM auth.role r
JOIN auth.permission p ON (
  (r.code='admin') OR
  (r.code='operator' AND p.code IN ('crm.customer.read','crm.customer.write','billing.invoice.read','billing.payment.write','support.ticket.read','support.ticket.write','noc.node.read','ops.change.read')) OR
  (r.code='engineer' AND p.code IN ('support.ticket.read','support.ticket.write','noc.node.read','noc.node.write','ops.change.read','ops.change.write')) OR
  (r.code='customer' AND p.code IN ('billing.invoice.read','support.ticket.read','support.ticket.write'))
)
ON CONFLICT DO NOTHING;

INSERT INTO noc.ip_pool(code, network, purpose)
VALUES
  ('CGNAT_MSK_01', '100.64.1.0/24', 'Абонентский CGNAT pool'),
  ('MGMT_MSK_01', '10.10.0.0/24', 'Управление сетевыми устройствами')
ON CONFLICT (code) DO NOTHING;

INSERT INTO noc.ip_assignment(ip_pool_id, connection_id, ip_address)
SELECT pool.ip_pool_id, conn.connection_id, conn.ipv4
FROM noc.ip_pool pool
JOIN crm.connection conn ON conn.ipv4 IS NOT NULL
WHERE pool.code='CGNAT_MSK_01'
ON CONFLICT DO NOTHING;

INSERT INTO noc.provisioning_task(contract_id, connection_id, status, requested_by, request_payload, result_payload, completed_at)
SELECT c.contract_id, conn.connection_id, 'done', u.user_id,
       jsonb_build_object('action','activate_service','tariff','HOME_100'),
       jsonb_build_object('vlan_id', conn.vlan_id, 'ipv4', conn.ipv4::text),
       now()
FROM crm.contract c
JOIN crm.connection conn ON conn.contract_id = c.contract_id
JOIN auth.user_account u ON u.email='engineer@isp.local'
WHERE c.contract_no='ISP-2026-0001'
  AND NOT EXISTS (
    SELECT 1
    FROM noc.provisioning_task pt
    WHERE pt.contract_id = c.contract_id
      AND pt.connection_id = conn.connection_id
      AND pt.request_payload->>'action' = 'activate_service'
  )
ON CONFLICT DO NOTHING;

INSERT INTO noc.device_config_snapshot(node_id, config_hash, config_text, captured_by)
SELECT n.node_id, encode(digest(n.name || '-baseline-2026', 'sha256'), 'hex'),
       'hostname ' || n.name || E'\ninterface gi0/1\n description demo-uplink\n',
       u.user_id
FROM noc.network_node n
JOIN auth.user_account u ON u.email='engineer@isp.local'
ON CONFLICT DO NOTHING;

INSERT INTO ops.change_request(title, risk, status, requested_by, approved_by, planned_start, planned_end, description, rollback_plan)
SELECT 'Плановое обновление конфигурации SW-ACCESS-01', 'medium', 'approved', e.user_id, a.user_id,
       now() + interval '1 day', now() + interval '1 day 2 hours',
       'Обновление access policy и проверка port-security.',
       'Восстановить предыдущую конфигурацию из noc.device_config_snapshot.'
FROM auth.user_account e
JOIN auth.user_account a ON a.email='admin@isp.local'
WHERE e.email='engineer@isp.local'
  AND NOT EXISTS (
    SELECT 1
    FROM ops.change_request cr
    WHERE cr.title = 'Плановое обновление конфигурации SW-ACCESS-01'
  )
ON CONFLICT DO NOTHING;

INSERT INTO ops.job_run(job_name, status, finished_at, details)
SELECT v.job_name, v.status, now(), v.details
FROM (
  VALUES
    ('billing.sp_generate_invoices', 'success', jsonb_build_object('period','current_month')),
    ('support.sp_escalate_sla_breaches', 'success', jsonb_build_object('checked','sla_queue')),
    ('notification.outbox_dispatch', 'success', jsonb_build_object('sent',0,'pending',(SELECT COUNT(*) FROM notification.outbox_event WHERE status='pending')))
) AS v(job_name, status, details)
WHERE NOT EXISTS (
  SELECT 1
  FROM ops.job_run jr
  WHERE jr.job_name = v.job_name
    AND jr.details = v.details
)
ON CONFLICT DO NOTHING;

-- Backfill ledger entries for demo data if trigger was added after seed data.
INSERT INTO billing.ledger_entry(account_id, invoice_id, entry_type, amount, description, occurred_at)
SELECT i.account_id, i.invoice_id, 'invoice_debit', i.total_amount, 'Backfilled invoice ledger', i.issued_at
FROM billing.invoice i
WHERE i.total_amount > 0
  AND NOT EXISTS (SELECT 1 FROM billing.ledger_entry le WHERE le.invoice_id=i.invoice_id AND le.entry_type='invoice_debit')
ON CONFLICT DO NOTHING;

INSERT INTO billing.ledger_entry(account_id, invoice_id, payment_id, entry_type, amount, description, occurred_at)
SELECT p.account_id, p.invoice_id, p.payment_id, 'payment_credit', p.amount, 'Backfilled payment ledger', p.paid_at
FROM billing.payment p
WHERE NOT EXISTS (SELECT 1 FROM billing.ledger_entry le WHERE le.payment_id=p.payment_id)
ON CONFLICT DO NOTHING;
