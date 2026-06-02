-- ISPNet Control Architect - principal-grade DB layer
-- Purpose: make the coursework database look and behave like a serious protected DB subsystem:
-- data governance, classification, retention, tenant/portal isolation, risk register,
-- testable integrity checks, operational runbooks, SLA/risk analytics and audit-ready views.

CREATE SCHEMA IF NOT EXISTS governance;
CREATE SCHEMA IF NOT EXISTS risk;
CREATE SCHEMA IF NOT EXISTS analytics;
CREATE SCHEMA IF NOT EXISTS qa;
CREATE SCHEMA IF NOT EXISTS sre;

-- =====================
-- GOVERNANCE / DATA CATALOG
-- =====================
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'data_classification' AND typnamespace = 'governance'::regnamespace) THEN
    CREATE TYPE governance.data_classification AS ENUM ('public','internal','confidential','personal_data','secret');
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'retention_action' AND typnamespace = 'governance'::regnamespace) THEN
    CREATE TYPE governance.retention_action AS ENUM ('keep','archive','anonymize','delete');
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS governance.data_asset (
  data_asset_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  schema_name text NOT NULL,
  object_name text NOT NULL,
  object_type text NOT NULL CHECK (object_type IN ('table','view','function','procedure')),
  owner_role text NOT NULL,
  business_term text NOT NULL,
  classification governance.data_classification NOT NULL DEFAULT 'internal',
  description text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT uq_data_asset UNIQUE (schema_name, object_name, object_type),
  CONSTRAINT cnc_data_asset_schema CHECK (schema_name ~ '^[a-z][a-z0-9_]*$'),
  CONSTRAINT cnc_data_asset_object CHECK (object_name ~ '^[a-z][a-z0-9_]*$')
);
CREATE INDEX IF NOT EXISTS ix_data_asset_classification ON governance.data_asset(classification);

CREATE TABLE IF NOT EXISTS governance.data_column_classification (
  column_classification_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  data_asset_id uuid NOT NULL REFERENCES governance.data_asset(data_asset_id) ON DELETE RESTRICT,
  column_name text NOT NULL,
  classification governance.data_classification NOT NULL,
  masking_rule text,
  is_key boolean NOT NULL DEFAULT false,
  is_nullable boolean NOT NULL DEFAULT true,
  description text NOT NULL,
  CONSTRAINT uq_column_classification UNIQUE (data_asset_id, column_name),
  CONSTRAINT cnc_column_name CHECK (column_name ~ '^[a-z][a-z0-9_]*$')
);

CREATE TABLE IF NOT EXISTS governance.retention_policy (
  retention_policy_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  data_asset_id uuid NOT NULL REFERENCES governance.data_asset(data_asset_id) ON DELETE RESTRICT,
  policy_code text NOT NULL UNIQUE,
  retention_days integer NOT NULL CHECK (retention_days > 0),
  retention_action governance.retention_action NOT NULL,
  legal_basis text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT cnc_retention_policy_code CHECK (policy_code ~ '^[A-Z0-9_]+$')
);

CREATE OR REPLACE FUNCTION governance.fn_mask_phone(p_phone text)
RETURNS text LANGUAGE plpgsql IMMUTABLE AS $$
BEGIN
  IF p_phone IS NULL OR length(regexp_replace(p_phone, '[^0-9]', '', 'g')) < 7 THEN
    RETURN NULL;
  END IF;
  RETURN regexp_replace(p_phone, '([0-9+])([0-9\-\s()]{3,})([0-9]{2})$', '\1***-**-\3');
END;
$$;

CREATE OR REPLACE VIEW governance.v_data_catalog AS
SELECT
  da.schema_name,
  da.object_name,
  da.object_type,
  da.owner_role,
  da.business_term,
  da.classification,
  rp.policy_code,
  rp.retention_days,
  rp.retention_action,
  da.description
FROM governance.data_asset da
LEFT JOIN governance.retention_policy rp ON rp.data_asset_id = da.data_asset_id
ORDER BY da.schema_name, da.object_name;

CREATE OR REPLACE VIEW governance.v_personal_data_map AS
SELECT
  da.schema_name,
  da.object_name,
  dcc.column_name,
  dcc.classification,
  COALESCE(dcc.masking_rule, 'none') AS masking_rule,
  dcc.description
FROM governance.data_asset da
JOIN governance.data_column_classification dcc ON dcc.data_asset_id = da.data_asset_id
WHERE dcc.classification IN ('personal_data','secret')
ORDER BY da.schema_name, da.object_name, dcc.column_name;

-- =====================
-- RISK REGISTER AND SECURITY EVIDENCE
-- =====================
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'risk_status' AND typnamespace = 'risk'::regnamespace) THEN
    CREATE TYPE risk.risk_status AS ENUM ('open','mitigated','accepted','transferred','closed');
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'risk_level' AND typnamespace = 'risk'::regnamespace) THEN
    CREATE TYPE risk.risk_level AS ENUM ('low','medium','high','critical');
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS risk.risk_register (
  risk_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  risk_code text NOT NULL UNIQUE,
  title text NOT NULL,
  asset text NOT NULL,
  threat text NOT NULL,
  vulnerability text NOT NULL,
  impact risk.risk_level NOT NULL,
  likelihood risk.risk_level NOT NULL,
  status risk.risk_status NOT NULL DEFAULT 'open',
  mitigation text NOT NULL,
  owner_role text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT cnc_risk_code CHECK (risk_code ~ '^RISK-[0-9]{3}$')
);
CREATE INDEX IF NOT EXISTS ix_risk_status ON risk.risk_register(status, impact, likelihood);
DROP TRIGGER IF EXISTS trg_risk_register_updated_at ON risk.risk_register;
CREATE TRIGGER trg_risk_register_updated_at
BEFORE UPDATE ON risk.risk_register
FOR EACH ROW EXECUTE FUNCTION util.set_updated_at();

CREATE TABLE IF NOT EXISTS risk.security_control (
  control_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  control_code text NOT NULL UNIQUE,
  source text NOT NULL,
  title text NOT NULL,
  implementation_status text NOT NULL CHECK (implementation_status IN ('implemented','partial','planned')),
  evidence_location text NOT NULL,
  description text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT cnc_control_code CHECK (control_code ~ '^[A-Z]+-[A-Z0-9]+(\.[0-9]+)*$')
);

CREATE TABLE IF NOT EXISTS risk.risk_control_link (
  risk_id uuid NOT NULL REFERENCES risk.risk_register(risk_id) ON DELETE RESTRICT,
  control_id uuid NOT NULL REFERENCES risk.security_control(control_id) ON DELETE RESTRICT,
  PRIMARY KEY (risk_id, control_id)
);
CREATE INDEX IF NOT EXISTS ix_risk_control_control ON risk.risk_control_link(control_id);

CREATE OR REPLACE VIEW risk.v_risk_control_matrix AS
SELECT
  rr.risk_code,
  rr.title AS risk_title,
  rr.asset,
  rr.impact,
  rr.likelihood,
  rr.status,
  sc.control_code,
  sc.source,
  sc.title AS control_title,
  sc.implementation_status,
  sc.evidence_location
FROM risk.risk_register rr
LEFT JOIN risk.risk_control_link rcl ON rcl.risk_id = rr.risk_id
LEFT JOIN risk.security_control sc ON sc.control_id = rcl.control_id
ORDER BY rr.risk_code, sc.control_code;

-- =====================
-- QA / QUALITY GATES
-- =====================
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'quality_gate_status' AND typnamespace = 'qa'::regnamespace) THEN
    CREATE TYPE qa.quality_gate_status AS ENUM ('passed','failed','warning','not_run');
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS qa.quality_gate (
  quality_gate_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  gate_code text NOT NULL UNIQUE,
  gate_name text NOT NULL,
  layer text NOT NULL CHECK (layer IN ('database','backend','frontend','security','docs','ops')),
  command text NOT NULL,
  expected_result text NOT NULL,
  status qa.quality_gate_status NOT NULL DEFAULT 'not_run',
  last_run_at timestamptz,
  evidence_path text,
  notes text,
  CONSTRAINT cnc_quality_gate_code CHECK (gate_code ~ '^QG-[0-9]{3}$')
);
CREATE INDEX IF NOT EXISTS ix_quality_gate_layer_status ON qa.quality_gate(layer, status);

CREATE OR REPLACE VIEW qa.v_release_readiness AS
SELECT
  layer,
  COUNT(*) AS total_gates,
  COUNT(*) FILTER (WHERE status='passed') AS passed_gates,
  COUNT(*) FILTER (WHERE status='failed') AS failed_gates,
  COUNT(*) FILTER (WHERE status='warning') AS warning_gates,
  COUNT(*) FILTER (WHERE status='not_run') AS not_run_gates,
  CASE
    WHEN COUNT(*) FILTER (WHERE status='failed') > 0 THEN 'blocked'
    WHEN COUNT(*) FILTER (WHERE status='not_run') > 0 THEN 'needs_run'
    WHEN COUNT(*) FILTER (WHERE status='warning') > 0 THEN 'review'
    ELSE 'ready'
  END AS readiness
FROM qa.quality_gate
GROUP BY layer
ORDER BY layer;

-- =====================
-- SRE / RUNBOOKS AND INCIDENT POSTMORTEMS
-- =====================
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'runbook_severity' AND typnamespace = 'sre'::regnamespace) THEN
    CREATE TYPE sre.runbook_severity AS ENUM ('info','minor','major','critical');
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS sre.runbook (
  runbook_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  runbook_code text NOT NULL UNIQUE,
  title text NOT NULL,
  severity sre.runbook_severity NOT NULL,
  trigger_condition text NOT NULL,
  diagnostic_query text NOT NULL,
  recovery_steps text NOT NULL,
  owner_role text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT cnc_runbook_code CHECK (runbook_code ~ '^RB-[A-Z0-9_]+$')
);

CREATE TABLE IF NOT EXISTS sre.postmortem (
  postmortem_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  outage_id uuid REFERENCES noc.outage(outage_id) ON DELETE RESTRICT,
  ticket_id uuid REFERENCES support.ticket(ticket_id) ON DELETE RESTRICT,
  summary text NOT NULL,
  root_cause text NOT NULL,
  customer_impact text NOT NULL,
  detection_gap text NOT NULL,
  prevention_action text NOT NULL,
  created_by uuid REFERENCES auth.user_account(user_id) ON DELETE RESTRICT,
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT chk_postmortem_target CHECK (outage_id IS NOT NULL OR ticket_id IS NOT NULL)
);
CREATE INDEX IF NOT EXISTS ix_postmortem_outage ON sre.postmortem(outage_id);
CREATE INDEX IF NOT EXISTS ix_postmortem_ticket ON sre.postmortem(ticket_id);

-- =====================
-- DOMAIN ANALYTICS
-- =====================
CREATE OR REPLACE VIEW analytics.v_ar_aging AS
SELECT
  c.customer_id,
  c.full_name,
  i.invoice_id,
  i.due_at,
  i.total_amount,
  billing.fn_invoice_outstanding(i.invoice_id) AS outstanding_amount,
  GREATEST((CURRENT_DATE - i.due_at), 0) AS days_overdue,
  CASE
    WHEN billing.fn_invoice_outstanding(i.invoice_id) = 0 THEN 'paid'
    WHEN CURRENT_DATE <= i.due_at THEN 'current'
    WHEN CURRENT_DATE - i.due_at BETWEEN 1 AND 30 THEN '1-30'
    WHEN CURRENT_DATE - i.due_at BETWEEN 31 AND 60 THEN '31-60'
    WHEN CURRENT_DATE - i.due_at BETWEEN 61 AND 90 THEN '61-90'
    ELSE '90+'
  END AS aging_bucket
FROM billing.invoice i
JOIN billing.account a ON a.account_id = i.account_id
JOIN crm.customer c ON c.customer_id = a.customer_id
WHERE i.status <> 'canceled';

CREATE OR REPLACE VIEW analytics.v_customer_health_score AS
SELECT
  c.customer_id,
  c.full_name,
  governance.fn_mask_phone(c.phone) AS masked_phone,
  COUNT(DISTINCT t.ticket_id) FILTER (WHERE t.status NOT IN ('resolved','closed')) AS active_tickets,
  COALESCE(SUM(aa.outstanding_amount), 0) AS debt_amount,
  COUNT(DISTINCT cp.connection_id) FILTER (WHERE cp.status='active') AS active_connections,
  GREATEST(0, LEAST(100,
    100
    - (COUNT(DISTINCT t.ticket_id) FILTER (WHERE t.status NOT IN ('resolved','closed')) * 15)
    - (CASE WHEN COALESCE(SUM(aa.outstanding_amount),0) > 0 THEN 25 ELSE 0 END)
    - (CASE WHEN COUNT(DISTINCT cp.connection_id) FILTER (WHERE cp.status='active') = 0 THEN 20 ELSE 0 END)
  ))::int AS health_score
FROM crm.customer c
LEFT JOIN support.ticket t ON t.customer_id = c.customer_id
LEFT JOIN analytics.v_ar_aging aa ON aa.customer_id = c.customer_id AND aa.outstanding_amount > 0
LEFT JOIN crm.contract ct ON ct.customer_id = c.customer_id
LEFT JOIN crm.connection cp ON cp.contract_id = ct.contract_id
WHERE c.deleted_at IS NULL
GROUP BY c.customer_id, c.full_name, c.phone;

CREATE OR REPLACE VIEW analytics.v_principal_dashboard AS
SELECT 'customers_total' AS metric, COUNT(*)::numeric AS value FROM crm.customer WHERE deleted_at IS NULL
UNION ALL SELECT 'active_connections', COUNT(*)::numeric FROM crm.connection WHERE status='active'
UNION ALL SELECT 'open_tickets', COUNT(*)::numeric FROM support.ticket WHERE status NOT IN ('resolved','closed')
UNION ALL SELECT 'open_risks', COUNT(*)::numeric FROM risk.risk_register WHERE status='open'
UNION ALL SELECT 'release_blockers', COUNT(*)::numeric FROM qa.quality_gate WHERE status='failed'
UNION ALL SELECT 'outbox_backlog', COUNT(*)::numeric FROM notification.outbox_event WHERE status IN ('pending','failed')
UNION ALL SELECT 'monthly_revenue', COALESCE(SUM(total_amount),0)::numeric FROM billing.invoice WHERE date_trunc('month', issued_at)=date_trunc('month', now());

CREATE OR REPLACE VIEW noc.v_customer_impact_map AS
SELECT
  n.node_id,
  n.name AS node_name,
  n.node_type,
  COUNT(DISTINCT cp.connection_id) AS affected_connections,
  COUNT(DISTINCT ct.customer_id) AS affected_customers,
  COUNT(DISTINCT t.ticket_id) FILTER (WHERE t.status NOT IN ('resolved','closed')) AS open_tickets
FROM noc.network_node n
JOIN noc.device_port p ON p.node_id = n.node_id
LEFT JOIN crm.connection cp ON cp.port_id = p.port_id AND cp.status='active'
LEFT JOIN crm.contract ct ON ct.contract_id = cp.contract_id
LEFT JOIN support.ticket t ON t.customer_id = ct.customer_id
GROUP BY n.node_id, n.name, n.node_type
ORDER BY affected_customers DESC, n.name;

CREATE OR REPLACE FUNCTION support.fn_sla_risk_score(p_ticket_id uuid)
RETURNS integer LANGUAGE plpgsql STABLE AS $$
DECLARE
  v_deadline timestamptz;
  v_status text;
  v_score integer;
BEGIN
  SELECT opened_at + make_interval(mins => sla_minutes), status::text INTO v_deadline, v_status
  FROM support.ticket WHERE ticket_id = p_ticket_id;
  IF v_status IN ('resolved','closed') THEN
    RETURN 0;
  END IF;
  IF v_deadline IS NULL THEN
    RETURN 50;
  END IF;
  v_score := CASE
    WHEN v_deadline < now() THEN 100
    WHEN v_deadline < now() + interval '2 hours' THEN 85
    WHEN v_deadline < now() + interval '8 hours' THEN 65
    WHEN v_deadline < now() + interval '24 hours' THEN 40
    ELSE 15
  END;
  RETURN v_score;
END;
$$;

CREATE OR REPLACE VIEW support.v_sla_control_tower AS
SELECT
  t.ticket_id,
  ('TCK-' || upper(substr(replace(t.ticket_id::text, '-', ''), 1, 8))) AS ticket_no,
  c.full_name,
  t.category,
  t.priority,
  t.status,
  (t.opened_at + make_interval(mins => t.sla_minutes)) AS sla_deadline_at,
  support.fn_sla_risk_score(t.ticket_id) AS sla_risk_score,
  CASE
    WHEN support.fn_sla_risk_score(t.ticket_id) >= 85 THEN 'critical_attention'
    WHEN support.fn_sla_risk_score(t.ticket_id) >= 60 THEN 'watch'
    ELSE 'normal'
  END AS queue_status
FROM support.ticket t
JOIN crm.customer c ON c.customer_id = t.customer_id
WHERE t.status NOT IN ('resolved','closed')
ORDER BY sla_risk_score DESC, t.created_at;

-- =====================
-- DBNS_884 NAMING AUDIT VIEW
-- =====================
CREATE OR REPLACE VIEW governance.v_dbns884_audit AS
SELECT
  table_schema,
  table_name,
  CASE
    WHEN table_schema LIKE 'sc_%' AND table_name LIKE 'tb_%' THEN 'strict_ok'
    WHEN table_schema IN ('auth','crm','billing','support','noc','audit','notification','ops','governance','risk','qa','sre','analytics') THEN 'domain_ok'
    ELSE 'review'
  END AS table_naming_status
FROM information_schema.tables
WHERE table_schema NOT IN ('pg_catalog','information_schema')
ORDER BY table_schema, table_name;
