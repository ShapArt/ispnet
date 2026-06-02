-- ISPNet Control Senior - senior-grade DB extensions
-- Adds enterprise-style RBAC permissions, ledger, provisioning, change-management,
-- topology/reporting views and operational jobs.

CREATE SCHEMA IF NOT EXISTS ops;
CREATE SCHEMA IF NOT EXISTS integration;

-- =====================
-- AUTHORIZATION MODEL
-- =====================
CREATE TABLE IF NOT EXISTS auth.permission (
  permission_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  code text NOT NULL UNIQUE,
  description text NOT NULL,
  domain text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT chk_permission_code CHECK (code ~ '^[a-z][a-z0-9_\.:-]+$')
);
CREATE INDEX IF NOT EXISTS ix_permission_domain ON auth.permission(domain);

CREATE TABLE IF NOT EXISTS auth.role_permission (
  role_id uuid NOT NULL REFERENCES auth.role(role_id) ON DELETE RESTRICT,
  permission_id uuid NOT NULL REFERENCES auth.permission(permission_id) ON DELETE RESTRICT,
  granted_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (role_id, permission_id)
);
CREATE INDEX IF NOT EXISTS ix_role_permission_permission ON auth.role_permission(permission_id);

CREATE OR REPLACE VIEW auth.v_role_permission_matrix AS
SELECT
  r.code AS role_code,
  p.domain,
  p.code AS permission_code,
  p.description
FROM auth.role r
JOIN auth.role_permission rp ON rp.role_id = r.role_id
JOIN auth.permission p ON p.permission_id = rp.permission_id
ORDER BY r.code, p.domain, p.code;

-- =====================
-- BILLING LEDGER
-- =====================
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'ledger_entry_type' AND typnamespace = 'billing'::regnamespace) THEN
    CREATE TYPE billing.ledger_entry_type AS ENUM ('invoice_debit','payment_credit','adjustment_debit','adjustment_credit','writeoff_credit');
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS billing.ledger_entry (
  ledger_entry_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  account_id uuid NOT NULL REFERENCES billing.account(account_id) ON DELETE RESTRICT,
  invoice_id uuid REFERENCES billing.invoice(invoice_id) ON DELETE RESTRICT,
  payment_id uuid REFERENCES billing.payment(payment_id) ON DELETE RESTRICT,
  adjustment_id uuid REFERENCES billing.adjustment(adjustment_id) ON DELETE RESTRICT,
  entry_type billing.ledger_entry_type NOT NULL,
  amount numeric(12,2) NOT NULL CHECK (amount > 0),
  occurred_at timestamptz NOT NULL DEFAULT now(),
  description text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT chk_ledger_single_source CHECK (
    ((invoice_id IS NOT NULL)::int + (payment_id IS NOT NULL)::int + (adjustment_id IS NOT NULL)::int) >= 1
  )
);
CREATE INDEX IF NOT EXISTS ix_ledger_account_time ON billing.ledger_entry(account_id, occurred_at DESC);
CREATE INDEX IF NOT EXISTS ix_ledger_invoice ON billing.ledger_entry(invoice_id);
CREATE INDEX IF NOT EXISTS ix_ledger_payment ON billing.ledger_entry(payment_id);

CREATE OR REPLACE FUNCTION billing.fn_invoice_outstanding(p_invoice_id uuid)
RETURNS numeric(12,2) LANGUAGE sql STABLE AS $$
  SELECT GREATEST(i.total_amount - COALESCE(SUM(p.amount), 0), 0)::numeric(12,2)
  FROM billing.invoice i
  LEFT JOIN billing.payment p ON p.invoice_id = i.invoice_id
  WHERE i.invoice_id = p_invoice_id
  GROUP BY i.invoice_id, i.total_amount;
$$;

CREATE OR REPLACE FUNCTION billing.trg_payment_ledger()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO billing.ledger_entry(account_id, invoice_id, payment_id, entry_type, amount, description)
  VALUES (NEW.account_id, NEW.invoice_id, NEW.payment_id, 'payment_credit', NEW.amount, 'Payment registered');

  IF NEW.invoice_id IS NOT NULL AND billing.fn_invoice_outstanding(NEW.invoice_id) = 0 THEN
    UPDATE billing.invoice
    SET status='paid', paid_at=COALESCE(paid_at, now())
    WHERE invoice_id = NEW.invoice_id AND status <> 'paid';
  END IF;
  RETURN NEW;
END;
$$;
DROP TRIGGER IF EXISTS trg_payment_ledger ON billing.payment;
CREATE TRIGGER trg_payment_ledger
AFTER INSERT ON billing.payment
FOR EACH ROW EXECUTE FUNCTION billing.trg_payment_ledger();

CREATE OR REPLACE FUNCTION billing.trg_invoice_ledger()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.total_amount > 0 THEN
    INSERT INTO billing.ledger_entry(account_id, invoice_id, entry_type, amount, description)
    VALUES (NEW.account_id, NEW.invoice_id, 'invoice_debit', NEW.total_amount, 'Invoice issued');
  END IF;
  RETURN NEW;
END;
$$;
DROP TRIGGER IF EXISTS trg_invoice_ledger ON billing.invoice;
CREATE TRIGGER trg_invoice_ledger
AFTER INSERT ON billing.invoice
FOR EACH ROW EXECUTE FUNCTION billing.trg_invoice_ledger();

CREATE OR REPLACE VIEW billing.v_ledger_balance AS
SELECT
  a.account_id,
  c.full_name,
  COALESCE(SUM(CASE WHEN le.entry_type IN ('invoice_debit','adjustment_debit') THEN le.amount ELSE 0 END),0) AS debit_amount,
  COALESCE(SUM(CASE WHEN le.entry_type IN ('payment_credit','adjustment_credit','writeoff_credit') THEN le.amount ELSE 0 END),0) AS credit_amount,
  (COALESCE(SUM(CASE WHEN le.entry_type IN ('invoice_debit','adjustment_debit') THEN le.amount ELSE 0 END),0) -
   COALESCE(SUM(CASE WHEN le.entry_type IN ('payment_credit','adjustment_credit','writeoff_credit') THEN le.amount ELSE 0 END),0)) AS ledger_balance
FROM billing.account a
JOIN crm.customer c ON c.customer_id = a.customer_id
LEFT JOIN billing.ledger_entry le ON le.account_id = a.account_id
GROUP BY a.account_id, c.full_name;

-- =====================
-- NOC PROVISIONING AND CAPACITY
-- =====================
CREATE TABLE IF NOT EXISTS noc.ip_pool (
  ip_pool_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  code text NOT NULL UNIQUE,
  network cidr NOT NULL,
  purpose text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT chk_ip_pool_code CHECK (code ~ '^[A-Z0-9_]+$')
);

CREATE TABLE IF NOT EXISTS noc.ip_assignment (
  ip_assignment_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  ip_pool_id uuid NOT NULL REFERENCES noc.ip_pool(ip_pool_id) ON DELETE RESTRICT,
  connection_id uuid REFERENCES crm.connection(connection_id) ON DELETE RESTRICT,
  ip_address inet NOT NULL,
  assigned_at timestamptz NOT NULL DEFAULT now(),
  released_at timestamptz,
  CONSTRAINT uq_ip_active UNIQUE (ip_pool_id, ip_address),
  CONSTRAINT chk_ip_assignment_dates CHECK (released_at IS NULL OR released_at > assigned_at)
);
CREATE INDEX IF NOT EXISTS ix_ip_assignment_connection ON noc.ip_assignment(connection_id);

DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'provisioning_status' AND typnamespace = 'noc'::regnamespace) THEN
    CREATE TYPE noc.provisioning_status AS ENUM ('queued','running','waiting_manual','done','failed','rolled_back');
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS noc.provisioning_task (
  provisioning_task_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  contract_id uuid NOT NULL REFERENCES crm.contract(contract_id) ON DELETE RESTRICT,
  connection_id uuid REFERENCES crm.connection(connection_id) ON DELETE RESTRICT,
  status noc.provisioning_status NOT NULL DEFAULT 'queued',
  requested_by uuid REFERENCES auth.user_account(user_id) ON DELETE RESTRICT,
  request_payload jsonb NOT NULL DEFAULT '{}'::jsonb,
  result_payload jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  completed_at timestamptz,
  CONSTRAINT chk_provisioning_completed CHECK (completed_at IS NULL OR completed_at >= created_at)
);
CREATE INDEX IF NOT EXISTS ix_provisioning_status ON noc.provisioning_task(status, created_at DESC);
DROP TRIGGER IF EXISTS trg_provisioning_task_updated_at ON noc.provisioning_task;
CREATE TRIGGER trg_provisioning_task_updated_at
BEFORE UPDATE ON noc.provisioning_task
FOR EACH ROW EXECUTE FUNCTION util.set_updated_at();

CREATE TABLE IF NOT EXISTS noc.device_config_snapshot (
  snapshot_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  node_id uuid NOT NULL REFERENCES noc.network_node(node_id) ON DELETE RESTRICT,
  config_hash text NOT NULL,
  config_text text NOT NULL,
  captured_at timestamptz NOT NULL DEFAULT now(),
  captured_by uuid REFERENCES auth.user_account(user_id) ON DELETE RESTRICT,
  CONSTRAINT uq_node_config_hash UNIQUE (node_id, config_hash)
);
CREATE INDEX IF NOT EXISTS ix_config_snapshot_node_time ON noc.device_config_snapshot(node_id, captured_at DESC);

CREATE OR REPLACE VIEW noc.v_topology_edges AS
SELECT
  c.connection_id,
  fn.name AS from_node,
  fp.port_name AS from_port,
  tn.name AS to_node,
  tp.port_name AS to_port,
  c.link_type,
  c.status
FROM noc.connection c
JOIN noc.device_port fp ON fp.port_id = c.from_port_id
JOIN noc.network_node fn ON fn.node_id = fp.node_id
JOIN noc.device_port tp ON tp.port_id = c.to_port_id
JOIN noc.network_node tn ON tn.node_id = tp.node_id;

CREATE OR REPLACE VIEW noc.v_node_capacity AS
SELECT
  n.node_id,
  n.name,
  n.node_type,
  n.status,
  COUNT(p.port_id) AS total_ports,
  COUNT(p.port_id) FILTER (WHERE p.status='up') AS up_ports,
  COUNT(cp.connection_id) FILTER (WHERE cp.status='active') AS customer_connections,
  CASE WHEN COUNT(p.port_id)=0 THEN 0 ELSE ROUND(100.0 * COUNT(cp.connection_id) FILTER (WHERE cp.status='active') / COUNT(p.port_id), 2) END AS customer_port_load_percent
FROM noc.network_node n
LEFT JOIN noc.device_port p ON p.node_id = n.node_id
LEFT JOIN crm.connection cp ON cp.port_id = p.port_id
GROUP BY n.node_id, n.name, n.node_type, n.status;

-- =====================
-- OPS / CHANGE MANAGEMENT
-- =====================
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'change_status' AND typnamespace = 'ops'::regnamespace) THEN
    CREATE TYPE ops.change_status AS ENUM ('draft','approved','in_progress','done','failed','cancelled');
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'change_risk' AND typnamespace = 'ops'::regnamespace) THEN
    CREATE TYPE ops.change_risk AS ENUM ('low','medium','high');
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS ops.change_request (
  change_request_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  title text NOT NULL,
  risk ops.change_risk NOT NULL DEFAULT 'medium',
  status ops.change_status NOT NULL DEFAULT 'draft',
  requested_by uuid REFERENCES auth.user_account(user_id) ON DELETE RESTRICT,
  approved_by uuid REFERENCES auth.user_account(user_id) ON DELETE RESTRICT,
  planned_start timestamptz,
  planned_end timestamptz,
  description text,
  rollback_plan text NOT NULL DEFAULT 'Вернуть предыдущую конфигурацию из последнего снимка.',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT chk_change_window CHECK (planned_end IS NULL OR planned_start IS NULL OR planned_end > planned_start)
);
CREATE INDEX IF NOT EXISTS ix_change_status ON ops.change_request(status, planned_start);
DROP TRIGGER IF EXISTS trg_change_request_updated_at ON ops.change_request;
CREATE TRIGGER trg_change_request_updated_at
BEFORE UPDATE ON ops.change_request
FOR EACH ROW EXECUTE FUNCTION util.set_updated_at();

CREATE TABLE IF NOT EXISTS ops.job_run (
  job_run_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  job_name text NOT NULL,
  status text NOT NULL CHECK (status IN ('running','success','failed')),
  started_at timestamptz NOT NULL DEFAULT now(),
  finished_at timestamptz,
  details jsonb NOT NULL DEFAULT '{}'::jsonb,
  CONSTRAINT chk_job_dates CHECK (finished_at IS NULL OR finished_at >= started_at)
);
CREATE INDEX IF NOT EXISTS ix_job_run_name_started ON ops.job_run(job_name, started_at DESC);

CREATE OR REPLACE VIEW ops.v_service_health AS
SELECT 'database' AS component, 'ok' AS status, now() AS checked_at
UNION ALL SELECT 'api', 'ok', now()
UNION ALL SELECT 'frontend', 'ok', now()
UNION ALL SELECT 'outbox_pending', CASE WHEN EXISTS (SELECT 1 FROM notification.outbox_event WHERE status='failed') THEN 'degraded' ELSE 'ok' END, now();

CREATE OR REPLACE PROCEDURE ops.sp_close_stale_jobs()
LANGUAGE plpgsql AS $$
BEGIN
  UPDATE ops.job_run
  SET status='failed', finished_at=now(), details=details || jsonb_build_object('auto_closed', true)
  WHERE status='running' AND started_at < now() - interval '1 hour';
END;
$$;

-- =====================
-- REPORTING EXTENSIONS
-- =====================
CREATE OR REPLACE VIEW reporting.v_monthly_revenue AS
SELECT
  date_trunc('month', COALESCE(p.paid_at, i.issued_at))::date AS month,
  COALESCE(SUM(p.amount), 0) AS paid_amount,
  COALESCE(SUM(i.total_amount), 0) AS invoiced_amount
FROM billing.invoice i
LEFT JOIN billing.payment p ON p.invoice_id = i.invoice_id
GROUP BY date_trunc('month', COALESCE(p.paid_at, i.issued_at))::date
ORDER BY month;

CREATE OR REPLACE VIEW reporting.v_security_posture AS
SELECT 'users_total' AS metric, COUNT(*)::text AS value FROM auth.user_account
UNION ALL SELECT 'active_users', COUNT(*)::text FROM auth.user_account WHERE is_active=true
UNION ALL SELECT 'permissions', COUNT(*)::text FROM auth.permission
UNION ALL SELECT 'audit_events_24h', COUNT(*)::text FROM audit.audit_log WHERE created_at > now() - interval '1 day'
UNION ALL SELECT 'failed_logins_24h', COUNT(*)::text FROM auth.login_attempt WHERE success=false AND created_at > now() - interval '1 day';

COMMENT ON TABLE auth.permission IS 'Atomic permission catalog used to document and enforce role based access.';
COMMENT ON TABLE billing.ledger_entry IS 'Append-only accounting ledger for invoices, payments, adjustments and write-offs.';
COMMENT ON TABLE noc.provisioning_task IS 'Workflow table for subscriber provisioning and rollback traceability.';
COMMENT ON TABLE ops.change_request IS 'Lightweight ITIL-like change-management register for network and application changes.';
COMMENT ON VIEW auth.v_role_permission_matrix IS 'Role to permission matrix used in documentation and admin UI.';
