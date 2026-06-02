
-- ==============================================================
-- 12_public_portal_and_mass_seed.sql
-- Финальный слой: публичный сайт, заявки на подключение и большая демо-наборка.
-- ==============================================================

CREATE TABLE IF NOT EXISTS crm.lead_request (
  lead_request_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  full_name text NOT NULL,
  phone text NOT NULL,
  address text NOT NULL,
  tariff_code text NOT NULL,
  source text NOT NULL DEFAULT 'public_site',
  status text NOT NULL DEFAULT 'new',
  operator_comment text,
  created_at timestamptz NOT NULL DEFAULT now(),
  processed_at timestamptz,
  CONSTRAINT cnc_lead_request_status CHECK (status IN ('new','in_progress','converted','rejected'))
);
CREATE INDEX IF NOT EXISTS ix_lead_request_status_created ON crm.lead_request(status, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_lead_request_phone ON crm.lead_request(phone);

INSERT INTO billing.tariff(code, name, monthly_fee, speed_down_mbps, speed_up_mbps, connection_fee)
VALUES
  ('HOME_300', 'Дом 300', 490, 300, 300, 0),
  ('HOME_700', 'Дом 700', 690, 700, 700, 0),
  ('PRO_1000', 'PRO 1000', 890, 1000, 1000, 0),
  ('SMB_STATIC', 'SMB Static', 1490, 500, 500, 1500)
ON CONFLICT (code) DO UPDATE SET
  name = EXCLUDED.name,
  monthly_fee = EXCLUDED.monthly_fee,
  speed_down_mbps = EXCLUDED.speed_down_mbps,
  speed_up_mbps = EXCLUDED.speed_up_mbps,
  connection_fee = EXCLUDED.connection_fee,
  is_active = true;

INSERT INTO crm.lead_request(full_name, phone, address, tariff_code, source, status, operator_comment)
SELECT
  src.full_name,
  src.phone,
  src.address,
  src.tariff_code,
  'public_site',
  src.status,
  'Демо-заявка для проверки публичного сайта и CRM'
FROM (
  SELECT
    gs,
    'Заявка с сайта №' || gs AS full_name,
    '+7 900 500-' || LPAD(gs::text, 2, '0') || '-' || LPAD((gs*7 % 100)::text, 2, '0') AS phone,
    'Москва, район ' || ((gs % 12)+1) || ', дом ' || (10+gs) AS address,
    (ARRAY['HOME_300','HOME_700','PRO_1000','SMB_STATIC'])[(gs % 4)+1] AS tariff_code,
    (ARRAY['new','in_progress','converted','rejected'])[(gs % 4)+1] AS status
  FROM generate_series(1, 48) gs
) src
WHERE NOT EXISTS (
  SELECT 1
  FROM crm.lead_request lr
  WHERE lr.phone = src.phone
    AND lr.source = 'public_site'
);

DO $$
DECLARE
  v_customer_id uuid;
  v_contract_id uuid;
  v_account_id uuid;
  v_tariff_id uuid;
  v_operator uuid;
  v_engineer uuid;
  gs int;
BEGIN
  SELECT user_id INTO v_operator FROM auth.user_account WHERE email = 'operator@isp.local' LIMIT 1;
  SELECT user_id INTO v_engineer FROM auth.user_account WHERE email = 'engineer@isp.local' LIMIT 1;

  FOR gs IN 1..80 LOOP
    INSERT INTO crm.customer(customer_type, full_name, email, phone, address)
    VALUES (
      'individual',
      'Демо Абонент ' || LPAD(gs::text, 3, '0'),
      'subscriber' || gs || '@demo.ispnet.ru',
      '+7 901 700-' || LPAD(gs::text, 2, '0') || '-' || LPAD((gs*3 % 100)::text, 2, '0'),
      'Москва, ул. Провайдерская, д. ' || gs
    )
    ON CONFLICT DO NOTHING
    RETURNING customer_id INTO v_customer_id;

    IF v_customer_id IS NULL THEN
      SELECT customer_id INTO v_customer_id FROM crm.customer WHERE email = 'subscriber' || gs || '@demo.ispnet.ru';
    END IF;

    INSERT INTO crm.contract(customer_id, contract_no, signed_at, status, service_address, notes)
    VALUES (
      v_customer_id,
      'ISP-2026-MASS-' || LPAD(gs::text, 4, '0'),
      DATE '2026-01-01' + (gs % 90),
      CASE WHEN gs % 13 = 0 THEN 'suspended'::crm.contract_status ELSE 'active'::crm.contract_status END,
      'Москва, ул. Провайдерская, д. ' || gs,
      'Массовый seed для демонстрации базы под нагрузкой'
    )
    ON CONFLICT (contract_no) DO NOTHING
    RETURNING contract_id INTO v_contract_id;

    IF v_contract_id IS NULL THEN
      SELECT contract_id INTO v_contract_id FROM crm.contract WHERE contract_no = 'ISP-2026-MASS-' || LPAD(gs::text, 4, '0');
    END IF;

    INSERT INTO billing.account(customer_id) VALUES (v_customer_id)
    ON CONFLICT (customer_id) DO UPDATE SET updated_at = now()
    RETURNING account_id INTO v_account_id;

    SELECT tariff_id INTO v_tariff_id
    FROM billing.tariff
    WHERE code = (ARRAY['HOME_300','HOME_700','PRO_1000','SMB_STATIC'])[(gs % 4)+1];

    INSERT INTO billing.contract_tariff(contract_id, tariff_id, effective_from)
    VALUES (v_contract_id, v_tariff_id, DATE '2026-01-01')
    ON CONFLICT DO NOTHING;

    INSERT INTO support.ticket(customer_id, contract_id, created_by, assigned_to, channel, category, priority, status, subject, description, sla_minutes)
    SELECT
      v_customer_id,
      v_contract_id,
      v_operator,
      v_engineer,
      'web',
      (ARRAY['connection','billing','outage','equipment','other'])[(gs % 5)+1]::support.ticket_category,
      (ARRAY['low','normal','high','critical'])[(gs % 4)+1]::support.ticket_priority,
      (ARRAY['new','in_progress','waiting_customer','resolved'])[(gs % 4)+1]::support.ticket_status,
      'Демо обращение №' || gs,
      'Сгенерированная заявка для проверки очереди, SLA и отчётности.',
      CASE WHEN gs % 4 = 0 THEN 60 WHEN gs % 3 = 0 THEN 240 ELSE 1440 END
    WHERE NOT EXISTS (
      SELECT 1
      FROM support.ticket t
      WHERE t.customer_id = v_customer_id
        AND t.subject = 'Демо обращение №' || gs
    );
  END LOOP;
END $$;

CALL billing.sp_generate_invoices(DATE '2026-04-01', DATE '2026-05-01', DATE '2026-05-10');

INSERT INTO billing.payment(account_id, invoice_id, amount, method, idempotency_key, ext_ref)
SELECT account_id, invoice_id, ROUND((total_amount * 0.75)::numeric, 2), 'card',
       'mass-demo-payment-' || rn, 'DEMO'
FROM (
  SELECT i.*, ROW_NUMBER() OVER (ORDER BY i.issued_at, i.invoice_id) AS rn
  FROM billing.invoice i
  WHERE i.status IN ('issued','overdue')
    AND i.total_amount > 0
) s
WHERE rn <= 25
ON CONFLICT DO NOTHING;

-- Уточняем статусы счетов после частичной оплаты: это демонстрационная логика.
UPDATE billing.invoice i
SET status = 'overdue'
WHERE status = 'issued'
  AND due_at < current_date;

-- Проверочные витрины для демонстрации.
CREATE OR REPLACE VIEW reporting.v_public_funnel AS
SELECT
  status,
  COUNT(*) AS leads_count,
  MIN(created_at) AS first_lead_at,
  MAX(created_at) AS last_lead_at
FROM crm.lead_request
GROUP BY status
ORDER BY status;

CREATE OR REPLACE VIEW reporting.v_demo_dataset_volume AS
SELECT 'customers' AS entity, COUNT(*)::bigint AS rows_count FROM crm.customer
UNION ALL SELECT 'contracts', COUNT(*) FROM crm.contract
UNION ALL SELECT 'tickets', COUNT(*) FROM support.ticket
UNION ALL SELECT 'invoices', COUNT(*) FROM billing.invoice
UNION ALL SELECT 'payments', COUNT(*) FROM billing.payment
UNION ALL SELECT 'lead_requests', COUNT(*) FROM crm.lead_request;
