-- Local evidence: this script is executed only after docker compose build and DB apply succeeded.
UPDATE qa.quality_gate
SET status = 'passed'::qa.quality_gate_status,
    last_run_at = now(),
    evidence_path = 'local PowerShell: apply_db.ps1',
    notes = 'SQL schema, seeds and validations applied with ON_ERROR_STOP=1.'
WHERE gate_code = 'QG-001';

UPDATE qa.quality_gate
SET status = 'passed'::qa.quality_gate_status,
    last_run_at = now(),
    evidence_path = 'local Docker: docker compose up -d --build',
    notes = 'Frontend image was built by Docker before DB apply was run.'
WHERE gate_code = 'QG-004';
