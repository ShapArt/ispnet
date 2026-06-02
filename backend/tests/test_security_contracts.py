from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_schema_uses_safe_deletes_and_audit():
    schema = (ROOT / "db" / "01_schema.sql").read_text(encoding="utf-8")
    assert "ON DELETE RESTRICT" in schema
    assert "audit.audit_log" in schema
    assert "notification.outbox_event" in schema
    assert "support.fn_ticket_sla_state" in schema


def test_frontend_has_portal_and_reports_pages():
    assert (ROOT / "frontend" / "app" / "portal" / "page.tsx").exists()
    assert (ROOT / "frontend" / "app" / "reports" / "page.tsx").exists()
    assert (ROOT / "frontend" / "app" / "audit" / "page.tsx").exists()
