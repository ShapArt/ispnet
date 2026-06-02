-- ISPNet Control Senior (portfolio-grade) - PostgreSQL schema
-- Focus: clean naming, strict constraints, safe deletes (RESTRICT), auditability.

CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS citext;

CREATE SCHEMA IF NOT EXISTS util;
CREATE SCHEMA IF NOT EXISTS auth;
CREATE SCHEMA IF NOT EXISTS crm;
CREATE SCHEMA IF NOT EXISTS billing;
CREATE SCHEMA IF NOT EXISTS support;
CREATE SCHEMA IF NOT EXISTS noc;
CREATE SCHEMA IF NOT EXISTS audit;
CREATE SCHEMA IF NOT EXISTS notification;
CREATE SCHEMA IF NOT EXISTS reporting;

-- =====================
-- UTIL
-- =====================
CREATE OR REPLACE FUNCTION util.set_updated_at()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  NEW.updated_at := now();
  RETURN NEW;
END;
$$;

-- Actor propagation from application layer (optional):
-- backend may set `SET LOCAL app.user_id = '<uuid>'` per request/transaction.
CREATE OR REPLACE FUNCTION util.actor_user_id()
RETURNS uuid LANGUAGE sql STABLE AS $$
  SELECT NULLIF(current_setting('app.user_id', true), '')::uuid;
$$;

-- Generic audit trigger (opt-in per table)
CREATE OR REPLACE FUNCTION util.audit_row_change()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  v_entity text := TG_TABLE_SCHEMA || '.' || TG_TABLE_NAME;
  v_action text := TG_OP;
  v_entity_id text;
BEGIN
  -- Entity id extraction (opt-in mapping for core tables)
  IF v_entity = 'crm.customer' THEN
    v_entity_id := COALESCE((CASE WHEN TG_OP='DELETE' THEN OLD.customer_id ELSE NEW.customer_id END)::text, NULL);
  ELSIF v_entity = 'support.ticket' THEN
    v_entity_id := COALESCE((CASE WHEN TG_OP='DELETE' THEN OLD.ticket_id ELSE NEW.ticket_id END)::text, NULL);
  ELSIF v_entity = 'billing.invoice' THEN
    v_entity_id := COALESCE((CASE WHEN TG_OP='DELETE' THEN OLD.invoice_id ELSE NEW.invoice_id END)::text, NULL);
  ELSIF v_entity = 'billing.payment' THEN
    v_entity_id := COALESCE((CASE WHEN TG_OP='DELETE' THEN OLD.payment_id ELSE NEW.payment_id END)::text, NULL);
  END IF;

  INSERT INTO audit.audit_log(actor_user_id, action, entity, entity_id, details)
  VALUES (
    util.actor_user_id(),
    lower(v_action),
    v_entity,
    v_entity_id,
    jsonb_build_object(
      'old', CASE WHEN v_action IN ('UPDATE','DELETE') THEN to_jsonb(OLD) ELSE NULL END,
      'new', CASE WHEN v_action IN ('INSERT','UPDATE') THEN to_jsonb(NEW) ELSE NULL END
    )
  );

  IF v_action = 'DELETE' THEN
    RETURN OLD;
  END IF;
  RETURN NEW;
END;
$$;

-- =====================
-- AUTH
-- =====================
CREATE TABLE IF NOT EXISTS auth.role (
  role_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  code text NOT NULL UNIQUE,
  name text NOT NULL
);

CREATE TABLE IF NOT EXISTS auth.user_account (
  user_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  email citext NOT NULL UNIQUE,
  password_hash text NOT NULL,
  full_name text NOT NULL,
  phone text,
  is_active boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

DROP TRIGGER IF EXISTS trg_user_updated_at ON auth.user_account;
CREATE TRIGGER trg_user_updated_at
BEFORE UPDATE ON auth.user_account
FOR EACH ROW EXECUTE FUNCTION util.set_updated_at();

CREATE TABLE IF NOT EXISTS auth.user_role (
  user_id uuid NOT NULL REFERENCES auth.user_account(user_id) ON DELETE RESTRICT,
  role_id uuid NOT NULL REFERENCES auth.role(role_id) ON DELETE RESTRICT,
  granted_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, role_id)
);
CREATE INDEX IF NOT EXISTS ix_user_role_user ON auth.user_role(user_id);
CREATE INDEX IF NOT EXISTS ix_user_role_role ON auth.user_role(role_id);

-- Refresh tokens: store hashed token to support logout/rotation.
CREATE TABLE IF NOT EXISTS auth.refresh_token (
  refresh_token_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES auth.user_account(user_id) ON DELETE RESTRICT,
  token_hash text NOT NULL,
  issued_at timestamptz NOT NULL DEFAULT now(),
  expires_at timestamptz NOT NULL,
  revoked_at timestamptz,
  user_agent text,
  ip inet,
  CONSTRAINT chk_rt_expires CHECK (expires_at > issued_at)
);
CREATE INDEX IF NOT EXISTS ix_refresh_token_user ON auth.refresh_token(user_id);
CREATE INDEX IF NOT EXISTS ix_refresh_token_expires ON auth.refresh_token(expires_at);


CREATE TABLE IF NOT EXISTS auth.login_attempt (
  login_attempt_id bigserial PRIMARY KEY,
  email citext NOT NULL,
  success boolean NOT NULL,
  ip inet,
  user_agent text,
  reason text,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_login_attempt_email_created ON auth.login_attempt(email, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_login_attempt_ip_created ON auth.login_attempt(ip, created_at DESC);

-- =====================
-- CRM
-- =====================
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'customer_type') THEN
    CREATE TYPE crm.customer_type AS ENUM ('individual','business');
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS crm.customer (
  customer_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  customer_type crm.customer_type NOT NULL,
  full_name text NOT NULL,
  legal_name text,
  inn text,
  kpp text,
  email citext,
  phone text,
  address text,
  deleted_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT chk_business_fields CHECK (
    (customer_type = 'individual') OR (legal_name IS NOT NULL AND inn IS NOT NULL)
  )
);
CREATE INDEX IF NOT EXISTS ix_customer_phone ON crm.customer(phone);
CREATE INDEX IF NOT EXISTS ix_customer_inn ON crm.customer(inn);
CREATE INDEX IF NOT EXISTS ix_customer_deleted_at ON crm.customer(deleted_at);
CREATE UNIQUE INDEX IF NOT EXISTS uq_customer_email_active ON crm.customer(email) WHERE email IS NOT NULL AND deleted_at IS NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_customer_phone_active ON crm.customer(phone) WHERE phone IS NOT NULL AND deleted_at IS NULL;

DROP TRIGGER IF EXISTS trg_customer_updated_at ON crm.customer;
CREATE TRIGGER trg_customer_updated_at
BEFORE UPDATE ON crm.customer
FOR EACH ROW EXECUTE FUNCTION util.set_updated_at();

DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'contract_status') THEN
    CREATE TYPE crm.contract_status AS ENUM ('draft','active','suspended','terminated');
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS crm.contract (
  contract_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  customer_id uuid NOT NULL REFERENCES crm.customer(customer_id) ON DELETE RESTRICT,
  contract_no text NOT NULL UNIQUE,
  signed_at date,
  status crm.contract_status NOT NULL DEFAULT 'draft',
  service_address text NOT NULL,
  notes text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_contract_customer ON crm.contract(customer_id);
CREATE INDEX IF NOT EXISTS ix_contract_status ON crm.contract(status);

DROP TRIGGER IF EXISTS trg_contract_updated_at ON crm.contract;
CREATE TRIGGER trg_contract_updated_at
BEFORE UPDATE ON crm.contract
FOR EACH ROW EXECUTE FUNCTION util.set_updated_at();



-- =====================
-- BILLING
-- =====================
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'service_type') THEN
    CREATE TYPE billing.service_type AS ENUM ('internet','tv','ip_telephony','static_ip','equipment_rent','other');
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS billing.tariff (
  tariff_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  code text NOT NULL UNIQUE,
  name text NOT NULL,
  monthly_fee numeric(12,2) NOT NULL CHECK (monthly_fee >= 0),
  speed_down_mbps int NOT NULL CHECK (speed_down_mbps > 0),
  speed_up_mbps int NOT NULL CHECK (speed_up_mbps > 0),
  connection_fee numeric(12,2) NOT NULL DEFAULT 0 CHECK (connection_fee >= 0),
  is_active boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
DROP TRIGGER IF EXISTS trg_tariff_updated_at ON billing.tariff;
CREATE TRIGGER trg_tariff_updated_at
BEFORE UPDATE ON billing.tariff
FOR EACH ROW EXECUTE FUNCTION util.set_updated_at();

CREATE TABLE IF NOT EXISTS billing.service (
  service_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  code text NOT NULL UNIQUE,
  name text NOT NULL,
  service_type billing.service_type NOT NULL,
  monthly_fee numeric(12,2) NOT NULL DEFAULT 0 CHECK (monthly_fee >= 0),
  is_active boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
DROP TRIGGER IF EXISTS trg_service_updated_at ON billing.service;
CREATE TRIGGER trg_service_updated_at
BEFORE UPDATE ON billing.service
FOR EACH ROW EXECUTE FUNCTION util.set_updated_at();

CREATE TABLE IF NOT EXISTS billing.account (
  account_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  customer_id uuid NOT NULL REFERENCES crm.customer(customer_id) ON DELETE RESTRICT,
  currency text NOT NULL DEFAULT 'RUB',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT uq_account_customer UNIQUE (customer_id)
);
CREATE INDEX IF NOT EXISTS ix_account_customer ON billing.account(customer_id);
DROP TRIGGER IF EXISTS trg_account_updated_at ON billing.account;
CREATE TRIGGER trg_account_updated_at
BEFORE UPDATE ON billing.account
FOR EACH ROW EXECUTE FUNCTION util.set_updated_at();

CREATE TABLE IF NOT EXISTS billing.contract_tariff (
  contract_id uuid NOT NULL REFERENCES crm.contract(contract_id) ON DELETE RESTRICT,
  tariff_id uuid NOT NULL REFERENCES billing.tariff(tariff_id) ON DELETE RESTRICT,
  effective_from date NOT NULL,
  effective_to date,
  PRIMARY KEY (contract_id, effective_from),
  CONSTRAINT chk_tariff_dates CHECK (effective_to IS NULL OR effective_to > effective_from)
);
CREATE INDEX IF NOT EXISTS ix_contract_tariff_contract ON billing.contract_tariff(contract_id);
CREATE INDEX IF NOT EXISTS ix_contract_tariff_tariff ON billing.contract_tariff(tariff_id);

CREATE TABLE IF NOT EXISTS billing.contract_service (
  contract_id uuid NOT NULL REFERENCES crm.contract(contract_id) ON DELETE RESTRICT,
  service_id uuid NOT NULL REFERENCES billing.service(service_id) ON DELETE RESTRICT,
  qty int NOT NULL DEFAULT 1 CHECK (qty > 0),
  effective_from date NOT NULL,
  effective_to date,
  PRIMARY KEY (contract_id, service_id, effective_from),
  CONSTRAINT chk_service_dates CHECK (effective_to IS NULL OR effective_to > effective_from)
);
CREATE INDEX IF NOT EXISTS ix_contract_service_contract ON billing.contract_service(contract_id);
CREATE INDEX IF NOT EXISTS ix_contract_service_service ON billing.contract_service(service_id);

DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'invoice_status') THEN
    CREATE TYPE billing.invoice_status AS ENUM ('draft','issued','paid','overdue','canceled');
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS billing.invoice (
  invoice_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  account_id uuid NOT NULL REFERENCES billing.account(account_id) ON DELETE RESTRICT,
  period_start date NOT NULL,
  period_end date NOT NULL,
  issued_at timestamptz NOT NULL DEFAULT now(),
  due_at date NOT NULL,
  status billing.invoice_status NOT NULL DEFAULT 'issued',
  total_amount numeric(12,2) NOT NULL DEFAULT 0 CHECK (total_amount >= 0),
  paid_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT chk_period CHECK (period_end > period_start),
  CONSTRAINT uq_invoice_period UNIQUE (account_id, period_start, period_end)
);
CREATE INDEX IF NOT EXISTS ix_invoice_account ON billing.invoice(account_id);
CREATE INDEX IF NOT EXISTS ix_invoice_status ON billing.invoice(status);
DROP TRIGGER IF EXISTS trg_invoice_updated_at ON billing.invoice;
CREATE TRIGGER trg_invoice_updated_at
BEFORE UPDATE ON billing.invoice
FOR EACH ROW EXECUTE FUNCTION util.set_updated_at();

DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'invoice_item_type') THEN
    CREATE TYPE billing.invoice_item_type AS ENUM ('tariff','service','penalty','adjustment');
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS billing.invoice_item (
  invoice_item_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  invoice_id uuid NOT NULL REFERENCES billing.invoice(invoice_id) ON DELETE RESTRICT,
  item_type billing.invoice_item_type NOT NULL,
  description text NOT NULL,
  qty int NOT NULL DEFAULT 1 CHECK (qty > 0),
  amount numeric(12,2) NOT NULL CHECK (amount >= 0),
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_invoice_item_invoice ON billing.invoice_item(invoice_id);

DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'payment_method') THEN
    CREATE TYPE billing.payment_method AS ENUM ('card','bank_transfer','cash','other');
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS billing.payment (
  payment_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  account_id uuid NOT NULL REFERENCES billing.account(account_id) ON DELETE RESTRICT,
  invoice_id uuid REFERENCES billing.invoice(invoice_id) ON DELETE RESTRICT,
  paid_at timestamptz NOT NULL DEFAULT now(),
  amount numeric(12,2) NOT NULL CHECK (amount > 0),
  method billing.payment_method NOT NULL,
  idempotency_key text,
  ext_ref text,
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT uq_payment_idem UNIQUE (account_id, idempotency_key)
);
CREATE INDEX IF NOT EXISTS ix_payment_account ON billing.payment(account_id);
CREATE INDEX IF NOT EXISTS ix_payment_invoice ON billing.payment(invoice_id);
CREATE INDEX IF NOT EXISTS ix_payment_paid_at ON billing.payment(paid_at);


-- Manual adjustments (credits/debits). These may later be reflected as invoice items.
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'adjustment_type' AND typnamespace = 'billing'::regnamespace) THEN
    CREATE TYPE billing.adjustment_type AS ENUM ('credit','debit');
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS billing.adjustment (
  adjustment_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  account_id uuid NOT NULL REFERENCES billing.account(account_id) ON DELETE RESTRICT,
  invoice_id uuid REFERENCES billing.invoice(invoice_id) ON DELETE RESTRICT,
  adjustment_type billing.adjustment_type NOT NULL,
  amount numeric(12,2) NOT NULL CHECK (amount > 0),
  reason text NOT NULL,
  created_by uuid REFERENCES auth.user_account(user_id) ON DELETE RESTRICT,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_adjustment_account ON billing.adjustment(account_id);
CREATE INDEX IF NOT EXISTS ix_adjustment_invoice ON billing.adjustment(invoice_id);

-- Function: current balance for account (invoices - payments)
CREATE OR REPLACE FUNCTION billing.fn_account_balance(p_account_id uuid)
RETURNS numeric(12,2) LANGUAGE sql STABLE AS $$
  SELECT
    COALESCE((SELECT SUM(total_amount) FROM billing.invoice WHERE account_id = p_account_id AND status IN ('issued','overdue','paid')), 0)
    -
    COALESCE((SELECT SUM(amount) FROM billing.payment WHERE account_id = p_account_id), 0);
$$;

-- Procedure: generate invoices for active contracts (demo-grade)
CREATE OR REPLACE PROCEDURE billing.sp_generate_invoices(p_period_start date, p_period_end date, p_due_at date)
LANGUAGE plpgsql AS $$
DECLARE
  rec record;
  v_account_id uuid;
  v_invoice_id uuid;
  v_tariff record;
  v_total numeric(12,2);
BEGIN
  FOR rec IN
    SELECT c.contract_id, c.customer_id
    FROM crm.contract c
    WHERE c.status = 'active'
  LOOP
    SELECT a.account_id INTO v_account_id FROM billing.account a WHERE a.customer_id = rec.customer_id LIMIT 1;
    IF v_account_id IS NULL THEN
      INSERT INTO billing.account(customer_id) VALUES (rec.customer_id) RETURNING account_id INTO v_account_id;
    END IF;

    IF EXISTS (
      SELECT 1 FROM billing.invoice i
      WHERE i.account_id=v_account_id AND i.period_start=p_period_start AND i.period_end=p_period_end
    ) THEN
      CONTINUE;
    END IF;

    INSERT INTO billing.invoice(account_id, period_start, period_end, due_at, status, total_amount)
    VALUES (v_account_id, p_period_start, p_period_end, p_due_at, 'issued', 0)
    RETURNING invoice_id INTO v_invoice_id;

    SELECT t.* INTO v_tariff
    FROM billing.contract_tariff ct
    JOIN billing.tariff t ON t.tariff_id = ct.tariff_id
    WHERE ct.contract_id = rec.contract_id
      AND ct.effective_from <= p_period_start
      AND (ct.effective_to IS NULL OR ct.effective_to > p_period_start)
    ORDER BY ct.effective_from DESC
    LIMIT 1;

    IF v_tariff.tariff_id IS NOT NULL THEN
      INSERT INTO billing.invoice_item(invoice_id, item_type, description, qty, amount)
      VALUES (v_invoice_id, 'tariff', 'Тариф: ' || v_tariff.name, 1, v_tariff.monthly_fee);
    END IF;

    INSERT INTO billing.invoice_item(invoice_id, item_type, description, qty, amount)
    SELECT
      v_invoice_id,
      'service',
      'Услуга: ' || s.name,
      cs.qty,
      (s.monthly_fee * cs.qty)
    FROM billing.contract_service cs
    JOIN billing.service s ON s.service_id = cs.service_id
    WHERE cs.contract_id = rec.contract_id
      AND cs.effective_from <= p_period_start
      AND (cs.effective_to IS NULL OR cs.effective_to > p_period_start)
      AND s.is_active = true;

    SELECT COALESCE(SUM(amount),0) INTO v_total
    FROM billing.invoice_item
    WHERE invoice_id = v_invoice_id;

    UPDATE billing.invoice SET total_amount = v_total WHERE invoice_id = v_invoice_id;
  END LOOP;
END;
$$;

-- =====================
-- SUPPORT
-- =====================
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'ticket_status') THEN
    CREATE TYPE support.ticket_status AS ENUM ('new','in_progress','waiting_customer','resolved','closed');
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'ticket_priority') THEN
    CREATE TYPE support.ticket_priority AS ENUM ('low','normal','high','critical');
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'ticket_category') THEN
    CREATE TYPE support.ticket_category AS ENUM ('connection','billing','outage','equipment','other');
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'ticket_channel') THEN
    CREATE TYPE support.ticket_channel AS ENUM ('web','phone','email','chat','other');
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS support.ticket (
  ticket_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  customer_id uuid REFERENCES crm.customer(customer_id) ON DELETE RESTRICT,
  contract_id uuid REFERENCES crm.contract(contract_id) ON DELETE RESTRICT,
  created_by uuid REFERENCES auth.user_account(user_id) ON DELETE RESTRICT,
  assigned_to uuid REFERENCES auth.user_account(user_id) ON DELETE RESTRICT,
  channel support.ticket_channel NOT NULL DEFAULT 'web',
  category support.ticket_category NOT NULL,
  priority support.ticket_priority NOT NULL DEFAULT 'normal',
  status support.ticket_status NOT NULL DEFAULT 'new',
  subject text NOT NULL,
  description text,
  sla_minutes int NOT NULL DEFAULT 1440 CHECK (sla_minutes > 0),
  opened_at timestamptz NOT NULL DEFAULT now(),
  resolved_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_ticket_status ON support.ticket(status);
CREATE INDEX IF NOT EXISTS ix_ticket_customer ON support.ticket(customer_id);
CREATE INDEX IF NOT EXISTS ix_ticket_assigned ON support.ticket(assigned_to);

DROP TRIGGER IF EXISTS trg_ticket_updated_at ON support.ticket;
CREATE TRIGGER trg_ticket_updated_at
BEFORE UPDATE ON support.ticket
FOR EACH ROW EXECUTE FUNCTION util.set_updated_at();

CREATE TABLE IF NOT EXISTS support.ticket_comment (
  comment_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  ticket_id uuid NOT NULL REFERENCES support.ticket(ticket_id) ON DELETE RESTRICT,
  author_user_id uuid REFERENCES auth.user_account(user_id) ON DELETE RESTRICT,
  body text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_ticket_comment_ticket ON support.ticket_comment(ticket_id);


-- Ticket lifecycle events (for traceability and analytics)
CREATE TABLE IF NOT EXISTS support.ticket_event (
  event_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  ticket_id uuid NOT NULL REFERENCES support.ticket(ticket_id) ON DELETE RESTRICT,
  actor_user_id uuid REFERENCES auth.user_account(user_id) ON DELETE RESTRICT,
  event_type text NOT NULL,
  old_value jsonb,
  new_value jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_ticket_event_ticket ON support.ticket_event(ticket_id);
CREATE INDEX IF NOT EXISTS ix_ticket_event_type ON support.ticket_event(event_type);

CREATE OR REPLACE FUNCTION support.trg_ticket_event_on_update()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  v_actor uuid := util.actor_user_id();
BEGIN
  IF NEW.status IS DISTINCT FROM OLD.status THEN
    INSERT INTO support.ticket_event(ticket_id, actor_user_id, event_type, old_value, new_value)
    VALUES (NEW.ticket_id, v_actor, 'status_change', jsonb_build_object('status', OLD.status), jsonb_build_object('status', NEW.status));
  END IF;

  IF NEW.assigned_to IS DISTINCT FROM OLD.assigned_to THEN
    INSERT INTO support.ticket_event(ticket_id, actor_user_id, event_type, old_value, new_value)
    VALUES (NEW.ticket_id, v_actor, 'assignee_change', jsonb_build_object('assigned_to', OLD.assigned_to), jsonb_build_object('assigned_to', NEW.assigned_to));
  END IF;

  IF NEW.priority IS DISTINCT FROM OLD.priority THEN
    INSERT INTO support.ticket_event(ticket_id, actor_user_id, event_type, old_value, new_value)
    VALUES (NEW.ticket_id, v_actor, 'priority_change', jsonb_build_object('priority', OLD.priority), jsonb_build_object('priority', NEW.priority));
  END IF;

  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_ticket_events ON support.ticket;
CREATE TRIGGER trg_ticket_events
AFTER UPDATE ON support.ticket
FOR EACH ROW EXECUTE FUNCTION support.trg_ticket_event_on_update();

-- =====================
-- NOC
-- =====================
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'node_type') THEN
    CREATE TYPE noc.node_type AS ENUM ('pop','olt','switch','router','server','other');
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'node_status') THEN
    CREATE TYPE noc.node_status AS ENUM ('up','degraded','down','maintenance');
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'port_type') THEN
    CREATE TYPE noc.port_type AS ENUM ('ethernet','pon','sfp','other');
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'port_status') THEN
    CREATE TYPE noc.port_status AS ENUM ('up','down','disabled','errdisabled');
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'link_type') THEN
    CREATE TYPE noc.link_type AS ENUM ('uplink','access','trunk','backhaul','other');
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS noc.network_node (
  node_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  node_type noc.node_type NOT NULL,
  name text NOT NULL,
  location text,
  mgmt_ip inet,
  status noc.node_status NOT NULL DEFAULT 'up',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT uq_node_name UNIQUE (name)
);
CREATE INDEX IF NOT EXISTS ix_node_status ON noc.network_node(status);

DROP TRIGGER IF EXISTS trg_node_updated_at ON noc.network_node;
CREATE TRIGGER trg_node_updated_at
BEFORE UPDATE ON noc.network_node
FOR EACH ROW EXECUTE FUNCTION util.set_updated_at();

CREATE TABLE IF NOT EXISTS noc.device_port (
  port_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  node_id uuid NOT NULL REFERENCES noc.network_node(node_id) ON DELETE RESTRICT,
  port_name text NOT NULL,
  port_type noc.port_type NOT NULL,
  status noc.port_status NOT NULL DEFAULT 'down',
  speed_mbps int CHECK (speed_mbps IS NULL OR speed_mbps > 0),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT uq_node_port UNIQUE (node_id, port_name)
);
CREATE INDEX IF NOT EXISTS ix_port_node ON noc.device_port(node_id);
CREATE INDEX IF NOT EXISTS ix_port_status ON noc.device_port(status);

DROP TRIGGER IF EXISTS trg_port_updated_at ON noc.device_port;
CREATE TRIGGER trg_port_updated_at
BEFORE UPDATE ON noc.device_port
FOR EACH ROW EXECUTE FUNCTION util.set_updated_at();

-- Connectivity/provisioning: binding contract to physical/logic network endpoints
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'connection_status' AND typnamespace = 'crm'::regnamespace) THEN
    CREATE TYPE crm.connection_status AS ENUM ('pending','active','suspended','terminated');
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS crm.connection (
  connection_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  contract_id uuid NOT NULL REFERENCES crm.contract(contract_id) ON DELETE RESTRICT,
  node_id uuid REFERENCES noc.network_node(node_id) ON DELETE RESTRICT,
  port_id uuid REFERENCES noc.device_port(port_id) ON DELETE RESTRICT,
  ipv4 inet,
  ipv6 inet,
  vlan_id int CHECK (vlan_id IS NULL OR (vlan_id >= 1 AND vlan_id <= 4094)),
  status crm.connection_status NOT NULL DEFAULT 'pending',
  activated_at timestamptz,
  deactivated_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT chk_conn_dates CHECK (deactivated_at IS NULL OR deactivated_at > activated_at)
);
CREATE INDEX IF NOT EXISTS ix_connection_contract ON crm.connection(contract_id);
CREATE INDEX IF NOT EXISTS ix_connection_node ON crm.connection(node_id);
CREATE INDEX IF NOT EXISTS ix_connection_port ON crm.connection(port_id);
CREATE INDEX IF NOT EXISTS ix_connection_status ON crm.connection(status);

DROP TRIGGER IF EXISTS trg_connection_updated_at ON crm.connection;
CREATE TRIGGER trg_connection_updated_at
BEFORE UPDATE ON crm.connection
FOR EACH ROW EXECUTE FUNCTION util.set_updated_at();

CREATE TABLE IF NOT EXISTS noc.connection (
  connection_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  from_port_id uuid NOT NULL REFERENCES noc.device_port(port_id) ON DELETE RESTRICT,
  to_port_id uuid NOT NULL REFERENCES noc.device_port(port_id) ON DELETE RESTRICT,
  link_type noc.link_type NOT NULL DEFAULT 'uplink',
  status noc.port_status NOT NULL DEFAULT 'up',
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT chk_no_self_link CHECK (from_port_id <> to_port_id),
  CONSTRAINT uq_link UNIQUE (from_port_id, to_port_id)
);
CREATE INDEX IF NOT EXISTS ix_connection_from ON noc.connection(from_port_id);
CREATE INDEX IF NOT EXISTS ix_connection_to ON noc.connection(to_port_id);


-- Outages / incidents in NOC domain (links to support tickets and affected nodes)
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'outage_status' AND typnamespace = 'noc'::regnamespace) THEN
    CREATE TYPE noc.outage_status AS ENUM ('investigating','identified','monitoring','resolved');
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS noc.outage (
  outage_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  title text NOT NULL,
  status noc.outage_status NOT NULL DEFAULT 'investigating',
  started_at timestamptz NOT NULL DEFAULT now(),
  ended_at timestamptz,
  description text,
  ticket_id uuid REFERENCES support.ticket(ticket_id) ON DELETE RESTRICT,
  created_by uuid REFERENCES auth.user_account(user_id) ON DELETE RESTRICT,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT chk_outage_dates CHECK (ended_at IS NULL OR ended_at > started_at)
);
CREATE INDEX IF NOT EXISTS ix_outage_status ON noc.outage(status);
CREATE INDEX IF NOT EXISTS ix_outage_started_at ON noc.outage(started_at);

DROP TRIGGER IF EXISTS trg_outage_updated_at ON noc.outage;
CREATE TRIGGER trg_outage_updated_at
BEFORE UPDATE ON noc.outage
FOR EACH ROW EXECUTE FUNCTION util.set_updated_at();

CREATE TABLE IF NOT EXISTS noc.outage_node (
  outage_id uuid NOT NULL REFERENCES noc.outage(outage_id) ON DELETE RESTRICT,
  node_id uuid NOT NULL REFERENCES noc.network_node(node_id) ON DELETE RESTRICT,
  PRIMARY KEY (outage_id, node_id)
);
CREATE INDEX IF NOT EXISTS ix_outage_node_node ON noc.outage_node(node_id);

-- =====================
-- AUDIT
-- =====================
CREATE TABLE IF NOT EXISTS audit.audit_log (
  audit_id bigserial PRIMARY KEY,
  actor_user_id uuid REFERENCES auth.user_account(user_id) ON DELETE RESTRICT,
  action text NOT NULL,
  entity text NOT NULL,
  entity_id text,
  details jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_audit_actor ON audit.audit_log(actor_user_id);
CREATE INDEX IF NOT EXISTS ix_audit_entity ON audit.audit_log(entity);

-- Enable DB-level audit for a small set of core tables (demo)
DROP TRIGGER IF EXISTS trg_audit_customer ON crm.customer;
CREATE TRIGGER trg_audit_customer
AFTER INSERT OR UPDATE OR DELETE ON crm.customer
FOR EACH ROW EXECUTE FUNCTION util.audit_row_change();

DROP TRIGGER IF EXISTS trg_audit_ticket ON support.ticket;
CREATE TRIGGER trg_audit_ticket
AFTER INSERT OR UPDATE OR DELETE ON support.ticket
FOR EACH ROW EXECUTE FUNCTION util.audit_row_change();

DROP TRIGGER IF EXISTS trg_audit_invoice ON billing.invoice;
CREATE TRIGGER trg_audit_invoice
AFTER INSERT OR UPDATE OR DELETE ON billing.invoice
FOR EACH ROW EXECUTE FUNCTION util.audit_row_change();

DROP TRIGGER IF EXISTS trg_audit_payment ON billing.payment;
CREATE TRIGGER trg_audit_payment
AFTER INSERT OR UPDATE OR DELETE ON billing.payment
FOR EACH ROW EXECUTE FUNCTION util.audit_row_change();


-- =====================
-- ADULT PROJECT EXTENSIONS: portal links, SLA policies, outbox, reporting views
-- =====================

-- Link a self-service user to a CRM customer. This keeps auth and CRM separate,
-- but allows the portal to apply object-level authorization.
CREATE TABLE IF NOT EXISTS crm.customer_user_link (
  customer_id uuid NOT NULL REFERENCES crm.customer(customer_id) ON DELETE RESTRICT,
  user_id uuid NOT NULL REFERENCES auth.user_account(user_id) ON DELETE RESTRICT,
  relation text NOT NULL DEFAULT 'owner',
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (customer_id, user_id),
  CONSTRAINT chk_customer_user_relation CHECK (relation IN ('owner','contact','billing_contact'))
);
CREATE INDEX IF NOT EXISTS ix_customer_user_link_user ON crm.customer_user_link(user_id);

-- SLA policies: support can change target times without changing code.
CREATE TABLE IF NOT EXISTS support.sla_policy (
  sla_policy_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  category support.ticket_category NOT NULL,
  priority support.ticket_priority NOT NULL,
  target_minutes int NOT NULL CHECK (target_minutes > 0),
  escalation_minutes int NOT NULL CHECK (escalation_minutes > 0),
  is_active boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT uq_sla_policy UNIQUE (category, priority)
);

CREATE OR REPLACE FUNCTION support.fn_ticket_sla_state(p_ticket_id uuid)
RETURNS text LANGUAGE plpgsql STABLE AS $$
DECLARE
  v_ticket support.ticket%ROWTYPE;
  v_due_at timestamptz;
BEGIN
  SELECT * INTO v_ticket FROM support.ticket WHERE ticket_id = p_ticket_id;
  IF NOT FOUND THEN
    RETURN 'unknown';
  END IF;
  IF v_ticket.status IN ('resolved','closed') THEN
    RETURN 'done';
  END IF;
  v_due_at := v_ticket.opened_at + make_interval(mins => v_ticket.sla_minutes);
  IF v_due_at < now() THEN
    RETURN 'breached';
  ELSIF v_due_at < now() + interval '2 hours' THEN
    RETURN 'risk';
  ELSE
    RETURN 'ok';
  END IF;
END;
$$;

CREATE OR REPLACE PROCEDURE support.sp_escalate_sla_breaches()
LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO support.ticket_event(ticket_id, actor_user_id, event_type, old_value, new_value)
  SELECT t.ticket_id, util.actor_user_id(), 'sla_escalation', NULL,
         jsonb_build_object('sla_state', support.fn_ticket_sla_state(t.ticket_id), 'priority', t.priority)
  FROM support.ticket t
  WHERE support.fn_ticket_sla_state(t.ticket_id) = 'breached'
    AND NOT EXISTS (
      SELECT 1 FROM support.ticket_event e
      WHERE e.ticket_id = t.ticket_id
        AND e.event_type = 'sla_escalation'
        AND e.created_at > now() - interval '1 day'
    );
END;
$$;

-- Outbox pattern: domain events are stored transactionally and can be delivered later.
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'outbox_status' AND typnamespace = 'notification'::regnamespace) THEN
    CREATE TYPE notification.outbox_status AS ENUM ('pending','processing','sent','failed');
  END IF;
END $$;

CREATE TABLE IF NOT EXISTS notification.outbox_event (
  outbox_event_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  event_type text NOT NULL,
  aggregate_type text NOT NULL,
  aggregate_id text NOT NULL,
  payload jsonb NOT NULL DEFAULT '{}'::jsonb,
  status notification.outbox_status NOT NULL DEFAULT 'pending',
  attempts int NOT NULL DEFAULT 0 CHECK (attempts >= 0),
  next_attempt_at timestamptz NOT NULL DEFAULT now(),
  created_at timestamptz NOT NULL DEFAULT now(),
  processed_at timestamptz
);
CREATE INDEX IF NOT EXISTS ix_outbox_pending ON notification.outbox_event(status, next_attempt_at);
CREATE INDEX IF NOT EXISTS ix_outbox_aggregate ON notification.outbox_event(aggregate_type, aggregate_id);

CREATE OR REPLACE FUNCTION support.trg_ticket_comment_outbox()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO notification.outbox_event(event_type, aggregate_type, aggregate_id, payload)
  VALUES (
    'support.ticket.comment_created',
    'support.ticket',
    NEW.ticket_id::text,
    jsonb_build_object('comment_id', NEW.comment_id, 'author_user_id', NEW.author_user_id)
  );
  RETURN NEW;
END;
$$;
DROP TRIGGER IF EXISTS trg_ticket_comment_outbox ON support.ticket_comment;
CREATE TRIGGER trg_ticket_comment_outbox
AFTER INSERT ON support.ticket_comment
FOR EACH ROW EXECUTE FUNCTION support.trg_ticket_comment_outbox();

-- Reporting views used by the UI, defense, and RPZ demo section.
CREATE OR REPLACE VIEW billing.v_account_balance AS
SELECT
  a.account_id,
  a.customer_id,
  c.full_name,
  billing.fn_account_balance(a.account_id) AS balance,
  COALESCE(SUM(i.total_amount) FILTER (WHERE i.status IN ('issued','overdue')), 0) AS open_invoices_amount,
  COALESCE(SUM(p.amount), 0) AS paid_amount
FROM billing.account a
JOIN crm.customer c ON c.customer_id = a.customer_id
LEFT JOIN billing.invoice i ON i.account_id = a.account_id
LEFT JOIN billing.payment p ON p.account_id = a.account_id
GROUP BY a.account_id, a.customer_id, c.full_name;

CREATE OR REPLACE VIEW support.v_ticket_sla_queue AS
SELECT
  t.ticket_id,
  t.subject,
  t.category,
  t.priority,
  t.status,
  t.opened_at,
  (t.opened_at + make_interval(mins => t.sla_minutes)) AS due_at,
  support.fn_ticket_sla_state(t.ticket_id) AS sla_state,
  c.full_name AS customer_name,
  u.full_name AS assignee_name
FROM support.ticket t
LEFT JOIN crm.customer c ON c.customer_id = t.customer_id
LEFT JOIN auth.user_account u ON u.user_id = t.assigned_to;

CREATE OR REPLACE VIEW noc.v_port_utilization AS
SELECT
  n.node_id,
  n.name,
  n.node_type,
  n.status,
  COUNT(p.port_id) AS total_ports,
  COUNT(p.port_id) FILTER (WHERE p.status = 'up') AS up_ports,
  COUNT(cp.connection_id) FILTER (WHERE cp.status = 'active') AS provisioned_customer_ports
FROM noc.network_node n
LEFT JOIN noc.device_port p ON p.node_id = n.node_id
LEFT JOIN crm.connection cp ON cp.port_id = p.port_id
GROUP BY n.node_id, n.name, n.node_type, n.status;

CREATE OR REPLACE VIEW reporting.v_dashboard_kpi AS
SELECT
  (SELECT COUNT(*) FROM crm.customer WHERE deleted_at IS NULL) AS customers_total,
  (SELECT COUNT(*) FROM crm.contract WHERE status = 'active') AS active_contracts,
  (SELECT COUNT(*) FROM support.ticket WHERE status NOT IN ('resolved','closed')) AS open_tickets,
  (SELECT COUNT(*) FROM support.v_ticket_sla_queue WHERE sla_state = 'breached') AS sla_breached,
  (SELECT COALESCE(SUM(total_amount),0) FROM billing.invoice WHERE status IN ('issued','overdue')) AS invoice_open_amount,
  (SELECT COUNT(*) FROM noc.network_node WHERE status IN ('degraded','down')) AS problematic_nodes;

CREATE OR REPLACE VIEW reporting.v_customer_360 AS
SELECT
  c.customer_id,
  c.full_name,
  c.customer_type,
  c.email,
  c.phone,
  COUNT(DISTINCT ct.contract_id) AS contracts_count,
  COUNT(DISTINCT st.ticket_id) FILTER (WHERE st.status NOT IN ('resolved','closed')) AS open_tickets,
  COALESCE(MAX(ab.balance), 0) AS current_balance,
  MAX(conn.status) AS connection_status
FROM crm.customer c
LEFT JOIN crm.contract ct ON ct.customer_id = c.customer_id
LEFT JOIN support.ticket st ON st.customer_id = c.customer_id
LEFT JOIN billing.v_account_balance ab ON ab.customer_id = c.customer_id
LEFT JOIN crm.connection conn ON conn.contract_id = ct.contract_id
WHERE c.deleted_at IS NULL
GROUP BY c.customer_id, c.full_name, c.customer_type, c.email, c.phone;

-- Useful comments for psql \d+ and for RPZ explanation.
COMMENT ON TABLE crm.customer_user_link IS 'Mapping between self-service portal users and CRM customers for object-level authorization.';
COMMENT ON TABLE support.sla_policy IS 'Editable SLA targets by ticket category and priority.';
COMMENT ON TABLE notification.outbox_event IS 'Transactional outbox for reliable domain event delivery.';
COMMENT ON VIEW reporting.v_dashboard_kpi IS 'Operational dashboard KPIs consumed by backend reports API.';
COMMENT ON VIEW reporting.v_customer_360 IS 'Aggregated customer profile view for CRM/NOC/support triage.';
