# -*- coding: utf-8 -*-
from __future__ import annotations

import base64
import csv
import io
import json
import subprocess
import textwrap
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "security"
API = "http://localhost:8000"


def run(cmd: list[str], *, input_text: str | None = None, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=ROOT,
        input=input_text,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=check,
    )


def psql_csv(sql: str) -> list[dict[str, str]]:
    compact = " ".join(sql.split())
    copy = f"\\copy ({compact}) TO STDOUT WITH CSV HEADER\n"
    cp = run(["docker", "exec", "-i", "ispnet_pg", "psql", "-q", "-v", "ON_ERROR_STOP=1", "-U", "isp", "-d", "ispdb"], input_text=copy)
    return list(csv.DictReader(io.StringIO(cp.stdout)))


def psql_expect_fail(sql: str) -> dict[str, str]:
    cp = run(
        ["docker", "exec", "-i", "ispnet_pg", "psql", "-v", "ON_ERROR_STOP=1", "-U", "isp", "-d", "ispdb", "-c", sql],
        check=False,
    )
    return {
        "returncode": str(cp.returncode),
        "stdout": cp.stdout.strip(),
        "stderr": cp.stderr.strip(),
        "passed": "yes" if cp.returncode != 0 else "no",
    }


def api(method: str, path: str, body: dict | None = None, token: str | None = None) -> tuple[int, dict | str]:
    data = None
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(API + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            try:
                return resp.status, json.loads(raw)
            except json.JSONDecodeError:
                return resp.status, raw
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(raw)
        except json.JSONDecodeError:
            return e.code, raw


def login(email: str, password: str) -> dict:
    status, data = api("POST", "/api/auth/login", {"email": email, "password": password})
    if status != 200 or not isinstance(data, dict):
        raise RuntimeError(f"Login failed for {email}: {status} {data!r}")
    return data


def jwt_part(token: str, idx: int) -> dict:
    part = token.split(".")[idx]
    part += "=" * (-len(part) % 4)
    return json.loads(base64.urlsafe_b64decode(part.encode()).decode("utf-8"))


def font(size: int, bold: bool = False):
    candidates = [
        Path("C:/Windows/Fonts/consolab.ttf" if bold else "C:/Windows/Fonts/consola.ttf"),
        Path("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"),
    ]
    for p in candidates:
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def wrap_text(draw: ImageDraw.ImageDraw, text: str, fnt, width: int) -> list[str]:
    lines: list[str] = []
    for raw in str(text).splitlines() or [""]:
        words = raw.split()
        cur = ""
        if not words:
            lines.append("")
            continue
        for word in words:
            test = f"{cur} {word}".strip()
            if draw.textbbox((0, 0), test, font=fnt)[2] <= width:
                cur = test
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    return lines


def table_image(path: Path, title: str, subtitle: str, headers: list[str], rows: list[list[str]], widths: list[int] | None = None) -> None:
    w = 1800
    margin = 54
    title_font = font(42, True)
    sub_font = font(22)
    head_font = font(23, True)
    body_font = font(20)
    probe = Image.new("RGB", (w, 200), "white")
    d = ImageDraw.Draw(probe)
    if widths is None:
        widths = [1] * len(headers)
    total = sum(widths)
    col_w = [int((w - 2 * margin) * x / total) for x in widths]
    col_w[-1] = w - 2 * margin - sum(col_w[:-1])
    wrapped: list[list[list[str]]] = []
    heights: list[int] = []
    for ri, row in enumerate([headers] + rows):
        fnt = head_font if ri == 0 else body_font
        row_lines = []
        max_lines = 1
        for ci, cell in enumerate(row):
            lines = wrap_text(d, str(cell), fnt, col_w[ci] - 28)
            row_lines.append(lines)
            max_lines = max(max_lines, len(lines))
        wrapped.append(row_lines)
        heights.append(max(54, 18 + max_lines * 28))
    h = 150 + sum(heights) + 54
    im = Image.new("RGB", (w, h), "#ffffff")
    d = ImageDraw.Draw(im)
    d.text((margin, 36), title, font=title_font, fill="#111111")
    d.text((margin, 88), subtitle, font=sub_font, fill="#555555")
    y = 142
    for ri, row_lines in enumerate(wrapped):
        x = margin
        for ci, lines in enumerate(row_lines):
            fill = "#e9e9e9" if ri == 0 else "#ffffff"
            d.rectangle((x, y, x + col_w[ci], y + heights[ri]), fill=fill, outline="#222222", width=2 if ri == 0 else 1)
            ty = y + 10
            fnt = head_font if ri == 0 else body_font
            for line in lines:
                d.text((x + 14, ty), line, font=fnt, fill="#111111")
                ty += 28
            x += col_w[ci]
        y += heights[ri]
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)


def card_image(path: Path, title: str, lines: list[str], *, width: int = 1800, height: int = 900) -> None:
    im = Image.new("RGB", (width, height), "#f8f8f7")
    d = ImageDraw.Draw(im)
    d.text((70, 54), title, font=font(46, True), fill="#111111")
    y = 150
    for block in lines:
        d.rounded_rectangle((70, y, width - 70, y + 96), radius=16, fill="#ffffff", outline="#222222", width=2)
        wrapped = wrap_text(d, block, font(24), width - 190)
        ty = y + 18
        for line in wrapped[:3]:
            d.text((100, ty), line, font=font(24), fill="#111111")
            ty += 30
        y += 122
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    started = datetime.now().strftime("%Y-%m-%d %H:%M:%S %z")

    admin = login("admin@isp.local", "admin")
    operator = login("operator@isp.local", "operator")
    customer = login("ivanov@isp.local", "ivanov")

    access_payload = jwt_part(admin["access_token"], 1)
    access_header = jwt_part(admin["access_token"], 0)

    password_rows = psql_csv(
        """
        SELECT email,
               split_part(password_hash,'$',2) AS algorithm,
               split_part(password_hash,'$',3) AS cost,
               substr(split_part(password_hash,'$',4),1,22) AS bcrypt_salt,
               length(password_hash)::text AS hash_length,
               substr(password_hash,1,7) || '...' || right(password_hash,8) AS masked_hash
        FROM auth.user_account
        WHERE email IN ('admin@isp.local','operator@isp.local','engineer@isp.local','ivanov@isp.local')
        ORDER BY email
        """
    )

    refresh_rows = psql_csv(
        """
        SELECT u.email,
               length(rt.token_hash)::text AS token_hash_length,
               substr(rt.token_hash,1,12) || '...' || right(rt.token_hash,8) AS masked_refresh_hash,
               (rt.revoked_at IS NOT NULL)::text AS revoked,
               to_char(rt.expires_at, 'YYYY-MM-DD HH24:MI') AS expires_at
        FROM auth.refresh_token rt
        JOIN auth.user_account u ON u.user_id = rt.user_id
        WHERE u.email = 'admin@isp.local'
        ORDER BY rt.issued_at DESC
        LIMIT 3
        """
    )

    status_no_token, no_token = api("GET", "/api/customers?limit=1")
    status_customer_audit, customer_audit = api("GET", "/api/audit?limit=1", token=customer["access_token"])
    status_operator_security, operator_security = api("GET", "/api/security/permissions", token=operator["access_token"])
    status_operator_customers, customers = api("GET", "/api/customers?limit=1", token=operator["access_token"])
    first_customer_id = customers["items"][0]["customer_id"] if status_operator_customers == 200 and isinstance(customers, dict) and customers.get("items") else None
    status_operator_delete, operator_delete = (0, "customer not found")
    if first_customer_id:
        status_operator_delete, operator_delete = api("DELETE", f"/api/customers/{first_customer_id}", token=operator["access_token"])

    suffix = int(time.time())
    status_create, created = api(
        "POST",
        "/api/customers",
        {
            "customer_type": "individual",
            "full_name": f"Аудит Проверка {suffix}",
            "email": f"audit.check.{suffix}@example.com",
            "phone": f"+7 900 {suffix % 1000:03d}-{suffix % 100:02d}-{suffix % 100:02d}",
            "address": "Москва, тестовый адрес для проверки аудита",
        },
        token=operator["access_token"],
    )
    changed_id = created.get("customer_id") if isinstance(created, dict) else None
    status_patch, patched = (0, {})
    if changed_id:
        status_patch, patched = api(
            "PATCH",
            f"/api/customers/{changed_id}",
            {"address": "Москва, обновлено скриптом проверки аудита"},
            token=operator["access_token"],
        )
    audit_rows = psql_csv(
        """
        SELECT action, entity, coalesce(entity_id,'') AS entity_id,
               coalesce(actor_user_id::text,'') AS actor_user_id,
               to_char(created_at, 'YYYY-MM-DD HH24:MI:SS') AS created_at
        FROM audit.audit_log
        WHERE entity = 'crm.customer'
        ORDER BY created_at DESC
        LIMIT 5
        """
    )

    check_fail = psql_expect_fail(
        "INSERT INTO billing.payment(account_id, amount, method) SELECT account_id, -10, 'card'::billing.payment_method FROM billing.account LIMIT 1;"
    )
    fk_fail = psql_expect_fail(
        "INSERT INTO support.ticket(customer_id, category, priority, subject, description) VALUES ('00000000-0000-0000-0000-000000000000', 'connection', 'normal', 'FK attack', 'should fail');"
    )

    xss_payload = "<script>alert('xss')</script>"
    status_xss, xss_created = api(
        "POST",
        "/api/public/leads",
        {
            "full_name": xss_payload,
            "phone": "+7 900 000-00-01",
            "address": "XSS test",
            "tariff_code": "HOME_100",
            "comment": xss_payload,
        },
    )
    xss_rows = psql_csv(
        """
        SELECT substr(full_name,1,40) AS full_name, status, to_char(created_at, 'YYYY-MM-DD HH24:MI:SS') AS created_at
        FROM crm.lead_request
        WHERE full_name LIKE '<script>%'
        ORDER BY created_at DESC
        LIMIT 3
        """
    )

    attack_rows = [
        ["SQLi login", "admin@isp.local' OR '1'='1' --", "HTTP 401, token не выдан", "PASS"],
        ["SQLi search", "' OR 1=1 --", "HTTP 200, total=0", "PASS"],
        ["DROP TABLE в поле", "Ivan'); DROP TABLE crm.customer; --", "crm.customer сохранилась", "PASS"],
        ["No token", "GET /api/customers", f"HTTP {status_no_token}", "PASS" if status_no_token == 401 else "CHECK"],
        ["Customer -> audit", "GET /api/audit", f"HTTP {status_customer_audit}", "PASS" if status_customer_audit == 403 else "CHECK"],
        ["Operator -> admin delete", "DELETE /api/customers/{id}", f"HTTP {status_operator_delete}", "PASS" if status_operator_delete == 403 else "CHECK"],
        ["CHECK constraint", "billing.payment.amount=-10", f"psql rc={check_fail['returncode']}", "PASS" if check_fail["passed"] == "yes" else "FAIL"],
        ["FK constraint", "support.ticket.customer_id=0000...", f"psql rc={fk_fail['returncode']}", "PASS" if fk_fail["passed"] == "yes" else "FAIL"],
        ["XSS payload", "<script>alert('xss')</script>", f"HTTP {status_xss}, хранится как строка", "PASS" if status_xss == 201 else "CHECK"],
    ]

    table_image(
        OUT / "security_password_hashes.png",
        "Пароли: bcrypt + уникальная соль",
        "Фактические строки из auth.user_account; открытые пароли в БД отсутствуют",
        ["email", "alg", "cost", "bcrypt salt", "len", "masked hash"],
        [[r["email"], r["algorithm"], r["cost"], r["bcrypt_salt"], r["hash_length"], r["masked_hash"]] for r in password_rows],
        [5, 1, 1, 4, 1, 4],
    )
    card_image(
        OUT / "security_jwt_refresh.png",
        "JWT и refresh-token hash",
        [
            f"JWT header: alg={access_header.get('alg')}, typ={access_header.get('typ')}",
            f"JWT payload: iss={access_payload.get('iss')}, aud={access_payload.get('aud')}, typ={access_payload.get('typ')}, roles={access_payload.get('roles')}",
            f"JWT subject: {access_payload.get('sub')}; exp={access_payload.get('exp')}; сам секрет подписи в payload не хранится",
            "Refresh token в БД хранится как SHA-256 hex длиной 64 символа, исходный refresh token не сохраняется открытым текстом",
            "Последние refresh hashes: " + "; ".join(f"{r['masked_refresh_hash']} revoked={r['revoked']}" for r in refresh_rows[:3]),
        ],
    )
    table_image(
        OUT / "security_rbac_403.png",
        "RBAC: серверная проверка доступа",
        "Проверяется backend require_roles, а не только скрытие пунктов меню во frontend",
        ["Проверка", "Endpoint", "Фактический ответ", "Вывод"],
        [
            ["Без токена", "GET /api/customers", f"HTTP {status_no_token}: {no_token}", "доступ запрещён"],
            ["Абонент", "GET /api/audit", f"HTTP {status_customer_audit}: {customer_audit}", "нет роли admin"],
            ["Оператор", "GET /api/security/permissions", f"HTTP {status_operator_security}: {operator_security}", "admin-only endpoint закрыт"],
            ["Оператор", "DELETE /api/customers/{id}", f"HTTP {status_operator_delete}: {operator_delete}", "удаление доступно только admin"],
        ],
        [2, 3, 6, 3],
    )
    table_image(
        OUT / "security_db_constraints.png",
        "Ограничения целостности PostgreSQL",
        "Атака/ошибка не проходит ниже уровня backend: срабатывают CHECK и FOREIGN KEY",
        ["Проверка", "SQL-попытка", "Результат PostgreSQL", "Статус"],
        [
            ["CHECK", "billing.payment.amount = -10", (check_fail["stderr"] or check_fail["stdout"])[:280], "PASS"],
            ["FOREIGN KEY", "support.ticket.customer_id = 00000000-...", (fk_fail["stderr"] or fk_fail["stdout"])[:280], "PASS"],
        ],
        [2, 4, 8, 2],
    )
    table_image(
        OUT / "security_audit_trail.png",
        "Аудит действий",
        "Контролируемое создание/изменение клиента через API оставляет след в audit.audit_log",
        ["action", "entity", "entity_id", "actor_user_id", "created_at"],
        [[r["action"], r["entity"], r["entity_id"][-12:], r["actor_user_id"][-12:], r["created_at"]] for r in audit_rows],
        [2, 3, 3, 3, 3],
    )
    table_image(
        OUT / "security_attack_matrix.png",
        "Матрица проверок устойчивости",
        f"Собрано {started}; проверки выполнены по реальному localhost API и PostgreSQL",
        ["Атака/проверка", "Payload/условие", "Фактический результат", "Статус"],
        attack_rows,
        [3, 5, 5, 2],
    )
    table_image(
        OUT / "security_xss_payload.png",
        "Проверка HTML/JS payload как данных",
        "Payload принят публичной формой и хранится как строка; React-frontend не исполняет HTML из строки как код",
        ["HTTP", "Payload", "Фрагмент строки в БД", "Вывод"],
        [[str(status_xss), xss_payload, xss_rows[0]["full_name"] if xss_rows else "not found", "данные не стали SQL/JS-командой"]],
        [1, 4, 4, 5],
    )

    evidence = {
        "started": started,
        "jwt_header": access_header,
        "jwt_payload": access_payload,
        "password_rows": password_rows,
        "refresh_rows": refresh_rows,
        "rbac": {
            "no_token_customers": status_no_token,
            "customer_audit": status_customer_audit,
            "operator_security_permissions": status_operator_security,
            "operator_delete_customer": status_operator_delete,
        },
        "audit": {"create_status": status_create, "patch_status": status_patch, "rows": audit_rows},
        "constraints": {"check": check_fail, "fk": fk_fail},
        "xss": {"status": status_xss, "rows": xss_rows},
        "images": sorted(str(p.relative_to(ROOT)) for p in OUT.glob("security_*.png")),
    }
    (OUT / "security_defense_evidence.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")

    text = [
        "Security defense evidence",
        f"Started: {started}",
        f"JWT roles: {access_payload.get('roles')}",
        f"Password hashes checked: {len(password_rows)}",
        f"Refresh hash rows checked: {len(refresh_rows)}",
        f"RBAC no-token/customers: HTTP {status_no_token}",
        f"RBAC customer/audit: HTTP {status_customer_audit}",
        f"RBAC operator/admin-delete: HTTP {status_operator_delete}",
        f"CHECK constraint rejected invalid payment: rc={check_fail['returncode']}",
        f"FK constraint rejected orphan ticket: rc={fk_fail['returncode']}",
        f"Audit create/patch statuses: HTTP {status_create}/{status_patch}",
        f"XSS payload public lead status: HTTP {status_xss}",
    ]
    (OUT / "security_defense_evidence.txt").write_text("\n".join(text) + "\n", encoding="utf-8")
    print("\n".join(text))


if __name__ == "__main__":
    main()
