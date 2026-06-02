-- ISPNet Control Senior - DBNS_884 / course naming compatibility layer
-- The application schema keeps readable product names. This schema demonstrates
-- strict educational naming rules: sc_ schema, tb_ relations, typed column prefixes,
-- pk_/fk_/cnu_/cnc_ constraints in documentation.

CREATE SCHEMA IF NOT EXISTS sc_ispn;

CREATE OR REPLACE VIEW sc_ispn.tb_customer AS
SELECT
  customer_id AS uuid_id_customer,
  customer_type::text AS cv_customer_type,
  full_name AS ct_full_name,
  legal_name AS ct_legal_name,
  inn AS cv_inn,
  kpp AS cv_kpp,
  email::text AS cv_email,
  phone AS cv_phone,
  address AS ct_address,
  deleted_at AS dt_deleted_at,
  created_at AS dt_created_at,
  updated_at AS dt_updated_at
FROM crm.customer;

CREATE OR REPLACE VIEW sc_ispn.tb_contract AS
SELECT
  contract_id AS uuid_id_contract,
  customer_id AS uuid_id_customer,
  contract_no AS cv_contract_no,
  signed_at AS dt_signed_at,
  status::text AS cv_status,
  service_address AS ct_service_address,
  notes AS ct_notes,
  created_at AS dt_created_at,
  updated_at AS dt_updated_at
FROM crm.contract;

CREATE OR REPLACE VIEW sc_ispn.tb_invoice AS
SELECT
  invoice_id AS uuid_id_invoice,
  account_id AS uuid_id_account,
  period_start AS dt_period_start,
  period_end AS dt_period_end,
  issued_at AS dt_issued_at,
  due_at AS dt_due_at,
  status::text AS cv_status,
  total_amount AS nn_total_amount,
  paid_at AS dt_paid_at,
  created_at AS dt_created_at,
  updated_at AS dt_updated_at
FROM billing.invoice;

CREATE OR REPLACE VIEW sc_ispn.tb_ticket AS
SELECT
  ticket_id AS uuid_id_ticket,
  customer_id AS uuid_id_customer,
  contract_id AS uuid_id_contract,
  created_by AS uuid_id_created_by,
  assigned_to AS uuid_id_assigned_to,
  category::text AS cv_category,
  priority::text AS cv_priority,
  status::text AS cv_status,
  subject AS ct_subject,
  description AS ct_description,
  sla_minutes AS ni_sla_minutes,
  opened_at AS dt_opened_at,
  resolved_at AS dt_resolved_at,
  created_at AS dt_created_at,
  updated_at AS dt_updated_at
FROM support.ticket;

CREATE OR REPLACE VIEW sc_ispn.tb_network_node AS
SELECT
  node_id AS uuid_id_node,
  node_type::text AS cv_node_type,
  name AS cv_name,
  location AS ct_location,
  mgmt_ip AS nt_mgmt_ip,
  status::text AS cv_status,
  created_at AS dt_created_at,
  updated_at AS dt_updated_at
FROM noc.network_node;

CREATE OR REPLACE VIEW sc_ispn.tb_audit_log AS
SELECT
  audit_id AS nb_id_audit,
  actor_user_id AS uuid_id_actor_user,
  action AS cv_action,
  entity AS cv_entity,
  entity_id AS cv_entity_id,
  details AS json_details,
  created_at AS dt_created_at
FROM audit.audit_log;

COMMENT ON SCHEMA sc_ispn IS 'DBNS_884-compatible presentation layer for course naming requirements.';
COMMENT ON VIEW sc_ispn.tb_customer IS 'tb_ view with typed prefixes: uuid_, cv_, ct_, dt_.';
