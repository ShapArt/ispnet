-- ISPNet Ultra - seed data

-- Roles
INSERT INTO auth.role(code, name) VALUES
  ('admin', 'Администратор'),
  ('operator', 'Оператор'),
  ('engineer', 'Инженер NOC'),
  ('customer', 'Абонент')
ON CONFLICT (code) DO NOTHING;

-- Users (passwords hashed by pgcrypto crypt)
WITH ins AS (
  INSERT INTO auth.user_account(email, password_hash, full_name, phone)
  VALUES
    ('admin@isp.local', crypt('admin', gen_salt('bf')), 'Администратор Системы', '+7-900-000-00-01'),
    ('operator@isp.local', crypt('operator', gen_salt('bf')), 'Оператор 1', '+7-900-000-00-02'),
    ('engineer@isp.local', crypt('engineer', gen_salt('bf')), 'Инженер NOC 1', '+7-900-000-00-03')
  ON CONFLICT (email) DO UPDATE SET full_name=EXCLUDED.full_name
  RETURNING user_id, email
)
INSERT INTO auth.user_role(user_id, role_id)
SELECT i.user_id, r.role_id
FROM ins i
JOIN auth.role r ON (
  (i.email='admin@isp.local' AND r.code='admin') OR
  (i.email='operator@isp.local' AND r.code='operator') OR
  (i.email='engineer@isp.local' AND r.code='engineer')
)
ON CONFLICT DO NOTHING;

-- Tariffs
INSERT INTO billing.tariff(code, name, monthly_fee, speed_down_mbps, speed_up_mbps, connection_fee)
VALUES
  ('HOME_100', 'Домашний 100', 650.00, 100, 50, 0),
  ('HOME_300', 'Домашний 300', 900.00, 300, 100, 0),
  ('BIZ_500', 'Бизнес 500', 2500.00, 500, 500, 0)
ON CONFLICT (code) DO NOTHING;

-- Add-on services
INSERT INTO billing.service(code, name, service_type, monthly_fee)
VALUES
  ('STATIC_IP', 'Статический IP', 'static_ip', 150.00),
  ('WIFI_RENT', 'Аренда Wi-Fi роутера', 'equipment_rent', 120.00)
ON CONFLICT (code) DO NOTHING;

-- Customers
INSERT INTO crm.customer(customer_type, full_name, legal_name, inn, kpp, email, phone, address)
VALUES
  ('individual', 'Иванов Иван', NULL, NULL, NULL, 'ivanov@ispnet-demo.ru', '+7-901-111-11-11', 'Москва, ул. Пушкина, д.1'),
  ('individual', 'Петров Петр', NULL, NULL, NULL, 'petrov@ispnet-demo.ru', '+7-902-222-22-22', 'Москва, ул. Ленина, д.2'),
  ('business', 'ООО "Сириус"', 'ООО "Сириус"', '7701000000', '770101001', 'ops@sirius-net.ru', '+7-903-333-33-33', 'Москва, пр-т Мира, д.10')
ON CONFLICT DO NOTHING;

UPDATE crm.customer
SET full_name = 'Иванов Иван', address = 'Москва, ул. Пушкина, д.1'
WHERE email = 'ivanov@ispnet-demo.ru' OR phone = '+7-901-111-11-11';

UPDATE crm.customer
SET full_name = 'Петров Петр', address = 'Москва, ул. Ленина, д.2'
WHERE email = 'petrov@ispnet-demo.ru' OR phone = '+7-902-222-22-22';

UPDATE crm.customer
SET full_name = 'ООО "Сириус"',
    legal_name = 'ООО "Сириус"',
    inn = '7701000000',
    kpp = '770101001',
    address = 'Москва, пр-т Мира, д.10'
WHERE email = 'ops@sirius-net.ru' OR phone = '+7-903-333-33-33';

-- Business details
UPDATE crm.customer
SET legal_name = 'ООО "Сириус"', inn='7701000000', kpp='770101001'
WHERE full_name='ООО "Сириус"' AND customer_type='business';

-- Contracts + accounts
DO $$
DECLARE
  c1 uuid;
  c2 uuid;
  c3 uuid;
  t_home uuid;
  t_biz uuid;
  s_static uuid;
  s_wifi uuid;
BEGIN
  SELECT customer_id INTO c1 FROM crm.customer WHERE full_name='Иванов Иван' LIMIT 1;
  SELECT customer_id INTO c2 FROM crm.customer WHERE full_name='Петров Петр' LIMIT 1;
  SELECT customer_id INTO c3 FROM crm.customer WHERE full_name='ООО "Сириус"' LIMIT 1;

  SELECT tariff_id INTO t_home FROM billing.tariff WHERE code='HOME_100' LIMIT 1;
  SELECT tariff_id INTO t_biz FROM billing.tariff WHERE code='BIZ_500' LIMIT 1;

  SELECT service_id INTO s_static FROM billing.service WHERE code='STATIC_IP' LIMIT 1;
  SELECT service_id INTO s_wifi FROM billing.service WHERE code='WIFI_RENT' LIMIT 1;

  INSERT INTO crm.contract(customer_id, contract_no, signed_at, status, service_address)
  VALUES
    (c1, 'ISP-2026-0001', current_date - 10, 'active', 'Москва, ул. Пушкина, д.1'),
    (c2, 'ISP-2026-0002', current_date - 5, 'active', 'Москва, ул. Ленина, д.2'),
    (c3, 'ISP-2026-0100', current_date - 30, 'active', 'Москва, пр-т Мира, д.10')
  ON CONFLICT (contract_no) DO NOTHING;

  -- Accounts (unique by customer)
  INSERT INTO billing.account(customer_id) SELECT c1 WHERE NOT EXISTS (SELECT 1 FROM billing.account WHERE customer_id=c1);
  INSERT INTO billing.account(customer_id) SELECT c2 WHERE NOT EXISTS (SELECT 1 FROM billing.account WHERE customer_id=c2);
  INSERT INTO billing.account(customer_id) SELECT c3 WHERE NOT EXISTS (SELECT 1 FROM billing.account WHERE customer_id=c3);

  -- Link tariffs
  INSERT INTO billing.contract_tariff(contract_id, tariff_id, effective_from)
  SELECT contract_id, t_home, current_date - 10 FROM crm.contract WHERE contract_no='ISP-2026-0001'
  ON CONFLICT DO NOTHING;

  INSERT INTO billing.contract_tariff(contract_id, tariff_id, effective_from)
  SELECT contract_id, t_home, current_date - 5 FROM crm.contract WHERE contract_no='ISP-2026-0002'
  ON CONFLICT DO NOTHING;

  INSERT INTO billing.contract_tariff(contract_id, tariff_id, effective_from)
  SELECT contract_id, t_biz, current_date - 30 FROM crm.contract WHERE contract_no='ISP-2026-0100'
  ON CONFLICT DO NOTHING;

  -- Add-ons
  INSERT INTO billing.contract_service(contract_id, service_id, qty, effective_from)
  SELECT contract_id, s_wifi, 1, current_date - 10 FROM crm.contract WHERE contract_no='ISP-2026-0001'
  ON CONFLICT DO NOTHING;

  INSERT INTO billing.contract_service(contract_id, service_id, qty, effective_from)
  SELECT contract_id, s_static, 1, current_date - 30 FROM crm.contract WHERE contract_no='ISP-2026-0100'
  ON CONFLICT DO NOTHING;

END $$;

-- NOC inventory
INSERT INTO noc.network_node(node_type, name, location, mgmt_ip, status)
VALUES
  ('pop', 'POP-MSK-01', 'Москва, ЦОД-1', '10.10.0.10', 'up'),
  ('router', 'RTR-MSK-01', 'Москва, ЦОД-1', '10.10.0.1', 'up'),
  ('switch', 'SW-ACCESS-01', 'Москва, ул. Пушкина, д.1', '10.20.1.2', 'degraded')
ON CONFLICT (name) DO NOTHING;

DO $$
DECLARE
  n1 uuid;
  n2 uuid;
  p1 uuid;
  p2 uuid;
BEGIN
  SELECT node_id INTO n1 FROM noc.network_node WHERE name='RTR-MSK-01' LIMIT 1;
  SELECT node_id INTO n2 FROM noc.network_node WHERE name='SW-ACCESS-01' LIMIT 1;

  INSERT INTO noc.device_port(node_id, port_name, port_type, status, speed_mbps)
  VALUES
    (n1, 'ge-0/0/0', 'ethernet', 'up', 1000),
    (n2, 'gi0/1', 'ethernet', 'up', 1000)
  ON CONFLICT DO NOTHING;

  SELECT port_id INTO p1 FROM noc.device_port WHERE node_id=n1 AND port_name='ge-0/0/0';
  SELECT port_id INTO p2 FROM noc.device_port WHERE node_id=n2 AND port_name='gi0/1';

  INSERT INTO noc.connection(from_port_id, to_port_id, link_type, status)
  VALUES (p1, p2, 'uplink', 'up')
  ON CONFLICT DO NOTHING;
END $$;

-- Tickets
DO $$
DECLARE
  cust uuid;
  con uuid;
  op uuid;
BEGIN
  SELECT customer_id INTO cust FROM crm.customer WHERE full_name='Иванов Иван' LIMIT 1;
  SELECT contract_id INTO con FROM crm.contract WHERE contract_no='ISP-2026-0001' LIMIT 1;
  SELECT user_id INTO op FROM auth.user_account WHERE email='operator@isp.local' LIMIT 1;

  INSERT INTO support.ticket(customer_id, contract_id, created_by, category, priority, subject, description, sla_minutes)
  SELECT cust, con, op, 'connection', 'high', 'Падает скорость вечером', 'В часы пик скорость падает до 10 Мбит/с', 720
  WHERE NOT EXISTS (
    SELECT 1
    FROM support.ticket t
    WHERE t.customer_id = cust
      AND t.subject = 'Падает скорость вечером'
  );
END $$;

-- Provisioning connection bindings (contract -> network port)
DO $$
DECLARE
  v_con_id uuid;
  v_node_id uuid;
  v_port_id uuid;
BEGIN
  SELECT c.contract_id INTO v_con_id FROM crm.contract c WHERE c.contract_no='ISP-2026-0001' LIMIT 1;
  SELECT n.node_id INTO v_node_id FROM noc.network_node n WHERE n.name='SW-ACCESS-01' LIMIT 1;
  SELECT p.port_id INTO v_port_id FROM noc.device_port p JOIN noc.network_node n ON n.node_id=p.node_id
    WHERE n.name='SW-ACCESS-01' AND p.port_name='gi0/1' LIMIT 1;

  IF v_con_id IS NOT NULL THEN
    INSERT INTO crm.connection(contract_id, node_id, port_id, ipv4, vlan_id, status, activated_at)
    SELECT v_con_id, v_node_id, v_port_id, '100.64.1.10', 100, 'active', now()
    WHERE NOT EXISTS (
      SELECT 1
      FROM crm.connection c
      WHERE c.contract_id = v_con_id
        AND c.port_id = v_port_id
    );
  END IF;
END $$;

-- Demo outage linked to a ticket and node
DO $$
DECLARE
  t_id uuid;
  n_id uuid;
  e_id uuid;
  o_id uuid;
BEGIN
  SELECT ticket_id INTO t_id FROM support.ticket ORDER BY created_at DESC LIMIT 1;
  SELECT node_id INTO n_id FROM noc.network_node WHERE name='SW-ACCESS-01' LIMIT 1;
  SELECT user_id INTO e_id FROM auth.user_account WHERE email='engineer@isp.local' LIMIT 1;

  IF t_id IS NOT NULL AND n_id IS NOT NULL THEN
    INSERT INTO noc.outage(title, status, description, ticket_id, created_by)
    SELECT 'Деградация доступа у абонентов (SW-ACCESS-01)', 'investigating', 'Наблюдаются потери пакетов на uplink', t_id, e_id
    WHERE NOT EXISTS (
      SELECT 1
      FROM noc.outage o
      WHERE o.ticket_id = t_id
        AND o.title = 'Деградация доступа у абонентов (SW-ACCESS-01)'
    )
    RETURNING outage_id INTO o_id;

    IF o_id IS NOT NULL THEN
      INSERT INTO noc.outage_node(outage_id, node_id)
      VALUES (o_id, n_id)
      ON CONFLICT DO NOTHING;
    END IF;

    -- Generate ticket events (status change) by updating ticket
    UPDATE support.ticket SET status='in_progress', assigned_to=e_id WHERE ticket_id=t_id;
  END IF;
END $$;


-- Adult project seed extensions: customer portal, SLA policies, richer dataset
INSERT INTO support.sla_policy(category, priority, target_minutes, escalation_minutes)
VALUES
  ('connection','critical',120,60), ('connection','high',720,240), ('connection','normal',1440,720),
  ('billing','normal',2880,1440), ('outage','critical',60,30), ('equipment','high',720,240)
ON CONFLICT (category, priority) DO UPDATE
SET target_minutes=EXCLUDED.target_minutes, escalation_minutes=EXCLUDED.escalation_minutes;

-- Customer self-service demo user
WITH u AS (
  INSERT INTO auth.user_account(email, password_hash, full_name, phone)
  VALUES ('ivanov@isp.local', crypt('ivanov', gen_salt('bf')), 'Иванов Иван', '+7-901-111-11-11')
  ON CONFLICT (email) DO UPDATE SET full_name=EXCLUDED.full_name
  RETURNING user_id
), r AS (
  SELECT role_id FROM auth.role WHERE code='customer'
)
INSERT INTO auth.user_role(user_id, role_id)
SELECT u.user_id, r.role_id FROM u CROSS JOIN r
ON CONFLICT DO NOTHING;

INSERT INTO crm.customer_user_link(customer_id, user_id, relation)
SELECT c.customer_id, u.user_id, 'owner'
FROM crm.customer c
JOIN auth.user_account u ON u.email='ivanov@isp.local'
WHERE c.full_name='Иванов Иван'
ON CONFLICT DO NOTHING;

-- More realistic customers/contracts for reporting pages
DO $$
DECLARE
  i int;
  c_id uuid;
  t_id uuid;
  acc_id uuid;
BEGIN
  SELECT tariff_id INTO t_id FROM billing.tariff WHERE code='HOME_300' LIMIT 1;
  FOR i IN 1..12 LOOP
    INSERT INTO crm.customer(customer_type, full_name, email, phone, address)
    VALUES ('individual', 'Демо Абонент ' || i, 'demo' || i || '@ispnet-demo.ru', '+7-905-100-' || lpad(i::text, 2, '0') || '-00', 'Москва, тестовый адрес, д.' || i)
    ON CONFLICT DO NOTHING
    RETURNING customer_id INTO c_id;

    IF c_id IS NOT NULL THEN
      INSERT INTO crm.contract(customer_id, contract_no, signed_at, status, service_address)
      VALUES (c_id, 'ISP-2026-D' || lpad(i::text, 4, '0'), current_date - (i * 3), 'active', 'Москва, тестовый адрес, д.' || i)
      ON CONFLICT DO NOTHING;
      INSERT INTO billing.account(customer_id) VALUES (c_id) ON CONFLICT DO NOTHING RETURNING account_id INTO acc_id;
      INSERT INTO billing.contract_tariff(contract_id, tariff_id, effective_from)
      SELECT contract_id, t_id, current_date - (i * 3) FROM crm.contract WHERE contract_no='ISP-2026-D' || lpad(i::text, 4, '0')
      ON CONFLICT DO NOTHING;
    END IF;
  END LOOP;
END $$;

-- Generate current and previous invoice periods to make charts/queries more convincing
CALL billing.sp_generate_invoices(date_trunc('month', current_date)::date, (date_trunc('month', current_date) + interval '1 month')::date, (current_date + 10));
CALL billing.sp_generate_invoices((date_trunc('month', current_date) - interval '1 month')::date, date_trunc('month', current_date)::date, (date_trunc('month', current_date) + interval '10 days')::date);

-- Payment sample and adjustment sample
INSERT INTO billing.payment(account_id, invoice_id, amount, method, idempotency_key, ext_ref)
SELECT a.account_id, i.invoice_id, LEAST(i.total_amount, 500.00), 'card', 'seed-payment-' || i.invoice_id::text, 'demo-acquiring'
FROM billing.invoice i
JOIN billing.account a ON a.account_id=i.account_id
WHERE i.total_amount > 0
ORDER BY i.created_at DESC
LIMIT 4
ON CONFLICT DO NOTHING;

INSERT INTO billing.adjustment(account_id, invoice_id, adjustment_type, amount, reason, created_by)
SELECT i.account_id, i.invoice_id, 'credit', 100.00, 'Демо-корректировка за деградацию сервиса', u.user_id
FROM billing.invoice i
CROSS JOIN auth.user_account u
WHERE u.email='operator@isp.local'
  AND NOT EXISTS (
    SELECT 1
    FROM billing.adjustment adj
    WHERE adj.reason = 'Демо-корректировка за деградацию сервиса'
  )
ORDER BY i.created_at DESC, i.invoice_id
LIMIT 1;

CALL support.sp_escalate_sla_breaches();
