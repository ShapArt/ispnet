-- ISPNet Ultra: query pack (for report / demo)
-- Notes: adapt to your variant; keep queries readable.

-- 1) Clients with active contracts (join + filter)
SELECT c.full_name, c.phone, ct.contract_no, ct.status
FROM crm.customer c
JOIN crm.contract ct ON ct.customer_id = c.customer_id
WHERE c.deleted_at IS NULL AND ct.status = 'active'
ORDER BY c.full_name;

-- 2) Current tariff for each active contract (window)
SELECT
  ct.contract_no,
  t.name AS tariff_name,
  t.monthly_fee,
  x.effective_from
FROM crm.contract ct
JOIN LATERAL (
  SELECT ct2.tariff_id, ct2.effective_from
  FROM billing.contract_tariff ct2
  WHERE ct2.contract_id = ct.contract_id
  ORDER BY ct2.effective_from DESC
  LIMIT 1
) x ON true
JOIN billing.tariff t ON t.tariff_id = x.tariff_id
WHERE ct.status = 'active'
ORDER BY ct.contract_no;

-- 3) Account balance (function)
SELECT a.account_id, c.full_name, billing.fn_account_balance(a.account_id) AS balance
FROM billing.account a
JOIN crm.customer c ON c.customer_id = a.customer_id
ORDER BY balance DESC;

-- 4) Top overdue invoices
SELECT i.invoice_id, c.full_name, i.period_start, i.period_end, i.due_at, i.total_amount
FROM billing.invoice i
JOIN billing.account a ON a.account_id = i.account_id
JOIN crm.customer c ON c.customer_id = a.customer_id
WHERE i.status IN ('issued','overdue') AND i.due_at < current_date
ORDER BY i.due_at ASC
LIMIT 20;

-- 5) Tickets by category / priority (group by)
SELECT category, priority, count(*) AS cnt
FROM support.ticket
GROUP BY category, priority
ORDER BY cnt DESC;

-- 6) SLA risk: tickets close to breach
SELECT
  ticket_id,
  subject,
  status,
  opened_at,
  sla_minutes,
  (opened_at + (sla_minutes || ' minutes')::interval) AS sla_deadline
FROM support.ticket
WHERE status IN ('new','in_progress','waiting_customer')
ORDER BY sla_deadline ASC;

-- 7) NOC: degraded/down nodes with their ports
SELECT n.name, n.status, p.port_name, p.status AS port_status
FROM noc.network_node n
LEFT JOIN noc.device_port p ON p.node_id = n.node_id
WHERE n.status IN ('degraded','down')
ORDER BY n.name, p.port_name;

-- 8) Audit log recent changes
SELECT created_at, entity, action, entity_id
FROM audit.audit_log
ORDER BY created_at DESC
LIMIT 50;

-- 9) Insert example: new customer
INSERT INTO crm.customer(customer_type, full_name, email, phone, address)
VALUES ('individual', 'Сидоров Сидор', 'sidorov@ispnet-demo.ru', '+7-904-444-44-44', 'Москва, ул. Тверская, д.7');

-- 10) Update example: assign ticket
UPDATE support.ticket
SET assigned_to = (SELECT user_id FROM auth.user_account WHERE email='engineer@isp.local')
WHERE ticket_id = (SELECT ticket_id FROM support.ticket ORDER BY created_at DESC LIMIT 1);
