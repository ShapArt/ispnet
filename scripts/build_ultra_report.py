# -*- coding: utf-8 -*-
from __future__ import annotations

import csv
import io
import json
import re
import subprocess
from collections import Counter
from pathlib import Path
from typing import Iterable

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "report"
SCREENSHOTS = ROOT / "docs" / "screenshots_mono"
VISUALS = ROOT / "docs" / "report_visuals"
OUT_DOCX = REPORT / "Пояснительная_записка_ISPNet_Control_ULTRA.docx"
OUT_PDF = REPORT / "Пояснительная_записка_ISPNet_Control_ULTRA.pdf"

PROJECT_SCHEMAS = [
    "util",
    "auth",
    "crm",
    "billing",
    "support",
    "noc",
    "audit",
    "notification",
    "reporting",
    "ops",
    "integration",
    "sc_ispn",
    "governance",
    "risk",
    "analytics",
    "qa",
    "sre",
]


def run(cmd: list[str], *, cwd: Path = ROOT, input_text: str | None = None) -> str:
    result = subprocess.run(
        cmd,
        cwd=str(cwd),
        input=input_text,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if result.returncode != 0:
        raise RuntimeError(f"{cmd!r} failed\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}")
    return result.stdout


def ensure_runtime() -> None:
    run(["docker", "compose", "up", "-d"])


def psql_csv(select_sql: str) -> list[dict[str, str]]:
    compact_sql = " ".join(select_sql.split())
    sql = f"\\copy ({compact_sql}) TO STDOUT WITH CSV HEADER\n"
    out = run(["docker", "exec", "-i", "ispnet_pg", "psql", "-q", "-v", "ON_ERROR_STOP=1", "-U", "isp", "-d", "ispdb"], input_text=sql)
    return list(csv.DictReader(io.StringIO(out)))


def read_text(path: Path, limit: int | None = None) -> str:
    text = path.read_text(encoding="utf-8", errors="replace")
    return text if limit is None else "\n".join(text.splitlines()[:limit])


def parse_routes() -> list[dict[str, str]]:
    router = read_text(ROOT / "backend/app/api/router.py")
    prefixes: dict[str, str] = {}
    for mod, prefix in re.findall(r'include_router\((\w+)\.router,\s*prefix="([^"]+)"', router):
        prefixes[mod] = prefix
    for mod in re.findall(r"include_router\((\w+)\.router,\s*tags=", router):
        prefixes.setdefault(mod, "")

    routes: list[dict[str, str]] = []
    for path in sorted((ROOT / "backend/app/api/routes").glob("*.py")):
        mod = path.stem
        src = read_text(path)
        for meth, route_path in re.findall(r"@router\.(get|post|put|patch|delete)\(\s*[\"']([^\"']+)", src):
            full_path = "/api" + prefixes.get(mod, "") + route_path
            full_path = re.sub(r"//+", "/", full_path)
            routes.append({"module": mod, "method": meth.upper(), "path": full_path, "file": path.relative_to(ROOT).as_posix()})
    return routes


def parse_frontend_pages() -> list[dict[str, str]]:
    pages: list[dict[str, str]] = []
    for path in sorted((ROOT / "frontend/app").rglob("page.tsx")):
        rel = path.relative_to(ROOT / "frontend/app")
        route = "/" + "/".join(rel.parts[:-1])
        route = "/" if route == "/" else route.replace("[id]", "{id}")
        src = read_text(path)
        h1 = ""
        m = re.search(r"<h1[^>]*>(.*?)</h1>", src, re.S)
        if m:
            h1 = re.sub(r"<.*?>", "", m.group(1)).strip()
        pages.append({"route": route, "file": path.relative_to(ROOT).as_posix(), "title": h1})
    return pages


def font(size: int, bold: bool = False):
    candidates = [
        Path("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"),
        Path("C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf"),
    ]
    for p in candidates:
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt, width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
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


def draw_box(draw: ImageDraw.ImageDraw, xy, title: str, lines: Iterable[str], *, fill="white", outline="#111111") -> None:
    x1, y1, x2, y2 = xy
    draw.rounded_rectangle(xy, radius=12, fill=fill, outline=outline, width=2)
    draw.text((x1 + 18, y1 + 14), title, font=font(26, True), fill="#111111")
    y = y1 + 52
    for line in lines:
        draw.text((x1 + 18, y), line, font=font(18), fill="#333333")
        y += 25


def arrow(draw: ImageDraw.ImageDraw, start, end, *, fill="#111111") -> None:
    draw.line([start, end], fill=fill, width=3)
    ex, ey = end
    sx, sy = start
    if abs(ex - sx) >= abs(ey - sy):
        sign = 1 if ex > sx else -1
        pts = [(ex, ey), (ex - sign * 16, ey - 9), (ex - sign * 16, ey + 9)]
    else:
        sign = 1 if ey > sy else -1
        pts = [(ex, ey), (ex - 9, ey - sign * 16), (ex + 9, ey - sign * 16)]
    draw.polygon(pts, fill=fill)


def save_architecture(path: Path) -> None:
    im = Image.new("RGB", (1800, 1050), "#f7f7f5")
    d = ImageDraw.Draw(im)
    d.text((70, 48), "Архитектура ISPNet Control", font=font(42, True), fill="#111111")
    d.text((70, 98), "контейнерный запуск: frontend + backend + PostgreSQL + проверочные скрипты", font=font(22), fill="#555555")
    draw_box(d, (80, 180, 430, 410), "Пользователь", ["браузер", "публичный сайт", "внутренний кабинет", "портал абонента"])
    draw_box(d, (560, 150, 950, 450), "Frontend", ["Next.js 14", "React 18", "TypeScript", "страницы app/*", "localhost:3000/3001"])
    draw_box(d, (1080, 150, 1470, 450), "Backend API", ["FastAPI", "SQLAlchemy", "Pydantic", "JWT/RBAC", "Swagger /api/docs"])
    draw_box(d, (1080, 610, 1470, 900), "PostgreSQL 16", ["18 схем", "48 таблиц", "59 FK", "23 триггера", "30 views"])
    draw_box(d, (560, 610, 950, 900), "Scripts / QA", ["apply_db.ps1", "smoke_api.ps1", "smoke_routes.ps1", "smoke_frontend.ps1", "full_check.ps1"])
    arrow(d, (430, 295), (560, 295))
    arrow(d, (950, 295), (1080, 295))
    arrow(d, (1275, 450), (1275, 610))
    arrow(d, (1080, 755), (950, 755))
    arrow(d, (755, 610), (755, 450))
    d.text((80, 970), "Рисунок: компонентная схема развёртывания и проверочного контура", font=font(20), fill="#555555")
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)


def save_flow(path: Path) -> None:
    im = Image.new("RGB", (1800, 900), "#fbfbfa")
    d = ImageDraw.Draw(im)
    d.text((70, 45), "Поток данных в рабочем сценарии", font=font(40, True), fill="#111111")
    boxes = [
        ((80, 210, 360, 390), "1. Заявка", ["посетитель", "форма /connect"]),
        ((470, 210, 750, 390), "2. API", ["POST /api/public/leads", "валидация Pydantic"]),
        ((860, 210, 1140, 390), "3. БД", ["crm.lead_request", "индексы и статусы"]),
        ((1250, 210, 1530, 390), "4. CRM", ["оператор видит lead", "создаёт клиента"]),
        ((470, 560, 750, 740), "5. Биллинг", ["договор", "счёт", "платёж"]),
        ((860, 560, 1140, 740), "6. Поддержка", ["ticket", "SLA", "comments"]),
        ((1250, 560, 1530, 740), "7. Аудит", ["audit_log", "outbox", "отчёты"]),
    ]
    for xy, title, lines in boxes:
        draw_box(d, xy, title, lines)
    arrow(d, (360, 300), (470, 300))
    arrow(d, (750, 300), (860, 300))
    arrow(d, (1140, 300), (1250, 300))
    arrow(d, (1390, 390), (610, 560))
    arrow(d, (750, 650), (860, 650))
    arrow(d, (1140, 650), (1250, 650))
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)


def save_security(path: Path) -> None:
    im = Image.new("RGB", (1800, 950), "#f8f8f7")
    d = ImageDraw.Draw(im)
    d.text((70, 45), "Защита доступа и SQL-слоя", font=font(40, True), fill="#111111")
    items = [
        ((80, 180, 420, 390), "Login", ["email/password", "bcrypt verify", "login_attempt"]),
        ((540, 180, 880, 390), "JWT", ["access token", "refresh token", "issuer/audience", "roles claim"]),
        ((1000, 180, 1340, 390), "RBAC", ["require_roles()", "admin/operator", "engineer/customer"]),
        ((1000, 560, 1340, 780), "DB session", ["set_config('app.user_id')", "триггеры знают actor"]),
        ((540, 560, 880, 780), "SQL input", ["Pydantic validation", "bind parameters", "SQLi check: PASS"]),
        ((80, 560, 420, 780), "Audit", ["audit.audit_log", "entity + action", "actor_user_id"]),
    ]
    for xy, title, lines in items:
        draw_box(d, xy, title, lines)
    arrow(d, (420, 285), (540, 285))
    arrow(d, (880, 285), (1000, 285))
    arrow(d, (1170, 390), (1170, 560))
    arrow(d, (1000, 670), (880, 670))
    arrow(d, (540, 670), (420, 670))
    arrow(d, (250, 560), (250, 390))
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)


def save_bar_chart(path: Path, title: str, rows: list[tuple[str, int]], *, width=1700, height=900, xlabel="") -> None:
    im = Image.new("RGB", (width, height), "#ffffff")
    d = ImageDraw.Draw(im)
    d.text((60, 40), title, font=font(40, True), fill="#111111")
    if xlabel:
        d.text((60, 88), xlabel, font=font(20), fill="#555555")
    chart_x = 360
    chart_y = 150
    chart_w = width - chart_x - 120
    bar_h = max(28, min(56, int((height - chart_y - 80) / max(1, len(rows)) - 12)))
    gap = 12
    max_v = max((v for _, v in rows), default=1)
    for i, (label, value) in enumerate(rows):
        y = chart_y + i * (bar_h + gap)
        d.text((60, y + 6), label, font=font(20), fill="#222222")
        bw = int(chart_w * value / max_v)
        d.rounded_rectangle((chart_x, y, chart_x + bw, y + bar_h), radius=8, fill="#222222")
        d.text((chart_x + bw + 15, y + 5), str(value), font=font(20, True), fill="#111111")
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)


def save_rbac(path: Path, role_counts: list[dict[str, str]]) -> None:
    im = Image.new("RGB", (1500, 760), "#ffffff")
    d = ImageDraw.Draw(im)
    d.text((60, 40), "Ролевая модель доступа", font=font(40, True), fill="#111111")
    d.text((60, 92), "количество разрешений по ролям и смысл доступа в интерфейсе", font=font(20), fill="#555555")
    roles = [(r["role_code"], int(r["permissions"])) for r in role_counts]
    desc = {
        "admin": "аудит, безопасность, отчёты, управление",
        "operator": "CRM, биллинг, обращения, NOC-read",
        "engineer": "NOC, provisioning, SRE, обращения",
        "customer": "личный кабинет, счета, обращения",
    }
    x, y = 80, 180
    for role, count in roles:
        draw_box(d, (x, y, x + 310, y + 210), role, [f"{count} permissions", desc.get(role, "")], fill="#f8f8f8")
        x += 350
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)


def save_table_image(path: Path, headers: list[str], rows: list[list[str]], *, font_size=22) -> None:
    width = 1800
    pad_x = 14
    pad_y = 10
    margin = 30
    header_font = font(font_size, True)
    body_font = font(max(17, font_size - 2))
    line_h = font_size + 8
    weights = table_widths(headers)
    total = sum(weights)
    col_widths = [int((width - 2 * margin) * w / total) for w in weights]
    col_widths[-1] = width - 2 * margin - sum(col_widths[:-1])

    probe = Image.new("RGB", (width, 100), "white")
    d = ImageDraw.Draw(probe)

    wrapped_rows: list[list[list[str]]] = []
    heights: list[int] = []
    all_rows = [headers] + rows
    for ri, row in enumerate(all_rows):
        fnt = header_font if ri == 0 else body_font
        wrapped: list[list[str]] = []
        max_lines = 1
        for ci, cell in enumerate(row):
            lines = wrap(d, str(cell), fnt, max(60, col_widths[ci] - 2 * pad_x))
            if not lines:
                lines = [""]
            wrapped.append(lines)
            max_lines = max(max_lines, len(lines))
        wrapped_rows.append(wrapped)
        heights.append(max(46, max_lines * line_h + 2 * pad_y))

    height = margin * 2 + sum(heights)
    im = Image.new("RGB", (width, height), "#ffffff")
    d = ImageDraw.Draw(im)
    y = margin
    for ri, wrapped in enumerate(wrapped_rows):
        x = margin
        row_h = heights[ri]
        fill = "#e9e9e9" if ri == 0 else "#ffffff"
        for ci, lines in enumerate(wrapped):
            w = col_widths[ci]
            d.rectangle((x, y, x + w, y + row_h), fill=fill, outline="#222222", width=2 if ri == 0 else 1)
            fnt = header_font if ri == 0 else body_font
            ty = y + pad_y
            for line in lines:
                d.text((x + pad_x, ty), line, font=fnt, fill="#111111")
                ty += line_h
            x += w
        y += row_h
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)


def collect_data() -> dict:
    schema_list = ",".join("'" + s + "'" for s in PROJECT_SCHEMAS)
    db_summary = psql_csv(
        f"""
        SELECT 'schemas' AS metric, count(*)::text AS value
        FROM information_schema.schemata
        WHERE schema_name NOT LIKE 'pg_%' AND schema_name <> 'information_schema'
        UNION ALL SELECT 'project_table_schemas', count(DISTINCT table_schema)::text
        FROM information_schema.tables
        WHERE table_schema IN ({schema_list}) AND table_type='BASE TABLE'
        UNION ALL SELECT 'tables', count(*)::text
        FROM information_schema.tables
        WHERE table_schema IN ({schema_list}) AND table_type='BASE TABLE'
        UNION ALL SELECT 'views', count(*)::text
        FROM information_schema.views
        WHERE table_schema IN ({schema_list})
        UNION ALL SELECT 'indexes', count(*)::text
        FROM pg_indexes WHERE schemaname IN ({schema_list})
        UNION ALL SELECT 'foreign_keys', count(*)::text
        FROM information_schema.table_constraints
        WHERE constraint_type='FOREIGN KEY' AND table_schema IN ({schema_list})
        UNION ALL SELECT 'functions', count(*)::text
        FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
        WHERE n.nspname IN ({schema_list}) AND p.prokind='f'
        UNION ALL SELECT 'procedures', count(*)::text
        FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
        WHERE n.nspname IN ({schema_list}) AND p.prokind='p'
        UNION ALL SELECT 'triggers', count(*)::text
        FROM pg_trigger t JOIN pg_class c ON c.oid=t.tgrelid JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE NOT t.tgisinternal AND n.nspname IN ({schema_list})
        """
    )
    schema_counts = psql_csv(
        f"""
        SELECT table_schema, count(*)::int AS tables
        FROM information_schema.tables
        WHERE table_schema IN ({schema_list}) AND table_type='BASE TABLE'
        GROUP BY table_schema
        ORDER BY tables DESC, table_schema
        """
    )
    row_counts = psql_csv(
        """
        SELECT schema_name, table_name, row_count FROM (
          SELECT 'audit' schema_name, 'audit_log' table_name, count(*)::bigint row_count FROM audit.audit_log
          UNION ALL SELECT 'billing','payment',count(*) FROM billing.payment
          UNION ALL SELECT 'billing','invoice',count(*) FROM billing.invoice
          UNION ALL SELECT 'crm','customer',count(*) FROM crm.customer
          UNION ALL SELECT 'billing','account',count(*) FROM billing.account
          UNION ALL SELECT 'crm','contract',count(*) FROM crm.contract
          UNION ALL SELECT 'support','ticket',count(*) FROM support.ticket
          UNION ALL SELECT 'crm','lead_request',count(*) FROM crm.lead_request
          UNION ALL SELECT 'auth','role',count(*) FROM auth.role
          UNION ALL SELECT 'auth','user_account',count(*) FROM auth.user_account
          UNION ALL SELECT 'noc','network_node',count(*) FROM noc.network_node
        ) s ORDER BY row_count DESC, schema_name, table_name
        """
    )
    fk_rows = psql_csv(
        f"""
        SELECT tc.table_schema, tc.table_name, kcu.column_name,
               ccu.table_schema AS foreign_table_schema,
               ccu.table_name AS foreign_table_name,
               ccu.column_name AS foreign_column_name
        FROM information_schema.table_constraints AS tc
        JOIN information_schema.key_column_usage AS kcu
          ON tc.constraint_name = kcu.constraint_name AND tc.table_schema = kcu.table_schema
        JOIN information_schema.constraint_column_usage AS ccu
          ON ccu.constraint_name = tc.constraint_name AND ccu.table_schema = tc.table_schema
        WHERE tc.constraint_type = 'FOREIGN KEY' AND tc.table_schema IN ({schema_list})
        ORDER BY tc.table_schema, tc.table_name, kcu.column_name
        """
    )
    selected_columns = psql_csv(
        """
        SELECT table_schema, table_name, column_name, data_type, is_nullable
        FROM information_schema.columns
        WHERE (table_schema, table_name) IN (
          ('auth','user_account'), ('auth','role'), ('auth','permission'), ('auth','role_permission'),
          ('crm','customer'), ('crm','contract'), ('crm','lead_request'),
          ('billing','account'), ('billing','invoice'), ('billing','payment'), ('billing','tariff'),
          ('support','ticket'), ('support','ticket_comment'),
          ('noc','network_node'), ('noc','device_port'), ('noc','connection'),
          ('audit','audit_log'), ('notification','outbox_event'),
          ('governance','data_asset'), ('risk','risk_register'), ('qa','quality_gate'), ('sre','runbook')
        )
        ORDER BY table_schema, table_name, ordinal_position
        """
    )
    routines = psql_csv(
        f"""
        SELECT n.nspname AS schema_name, p.proname,
               CASE p.prokind WHEN 'f' THEN 'function' WHEN 'p' THEN 'procedure' ELSE p.prokind::text END AS kind
        FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
        WHERE n.nspname IN ({schema_list}) AND p.prokind IN ('f','p')
        ORDER BY kind, schema_name, proname
        """
    )
    release = psql_csv("SELECT layer,total_gates,passed_gates,failed_gates,warning_gates,not_run_gates,readiness FROM qa.v_release_readiness ORDER BY layer")
    dashboard = psql_csv("SELECT metric, value FROM analytics.v_principal_dashboard ORDER BY metric")
    role_counts = psql_csv("SELECT role_code, count(*)::int AS permissions FROM auth.v_role_permission_matrix GROUP BY role_code ORDER BY role_code")
    data_catalog = psql_csv("SELECT schema_name, object_name, classification, policy_code FROM governance.v_data_catalog ORDER BY schema_name, object_name")
    risk_matrix = psql_csv("SELECT risk_code, impact, likelihood, status, control_code, implementation_status FROM risk.v_risk_control_matrix ORDER BY risk_code")
    return {
        "db_summary": {row["metric"]: row["value"] for row in db_summary},
        "schema_counts": schema_counts,
        "row_counts": row_counts,
        "fk_rows": fk_rows,
        "selected_columns": selected_columns,
        "routines": routines,
        "release": release,
        "dashboard": dashboard,
        "role_counts": role_counts,
        "data_catalog": data_catalog,
        "risk_matrix": risk_matrix,
        "routes": parse_routes(),
        "frontend_pages": parse_frontend_pages(),
    }


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_width(cell, cm: float) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.first_child_found_in("w:tcW")
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn("w:type"), "dxa")
    tc_w.set(qn("w:w"), str(int(cm * 567)))


def table_widths(headers: list[str]) -> list[float]:
    n = len(headers)
    if n == 2:
        return [5.2, 10.8]
    if n == 3:
        return [4.0, 5.2, 6.8]
    if n == 4:
        return [2.6, 5.2, 3.2, 5.0]
    if n == 5:
        return [1.6, 4.2, 4.0, 4.0, 2.2]
    if n == 6:
        return [2.0, 2.4, 2.4, 2.4, 2.8, 4.0]
    return [16.0 / max(n, 1)] * n


def set_cell_text(cell, text: str, *, bold=False, size=9) -> None:
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    run_ = p.add_run(str(text))
    run_.bold = bold
    run_.font.name = "Times New Roman"
    run_.font.size = Pt(size)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def add_table(doc: Document, headers: list[str], rows: list[list[str]], *, font_size=9) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.autofit = False
    widths = table_widths(headers)
    for i, h in enumerate(headers):
        set_cell_text(table.rows[0].cells[i], h, bold=True, size=font_size)
        set_cell_shading(table.rows[0].cells[i], "E7E7E7")
        set_cell_width(table.rows[0].cells[i], widths[i])
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            set_cell_text(cells[i], value, size=font_size)
            set_cell_width(cells[i], widths[i])
    doc.add_paragraph()


def add_field(paragraph, instr: str) -> None:
    run_ = paragraph.add_run()
    fld_char = OxmlElement("w:fldChar")
    fld_char.set(qn("w:fldCharType"), "begin")
    run_._r.append(fld_char)
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = instr
    run_._r.append(instr_text)
    fld_char = OxmlElement("w:fldChar")
    fld_char.set(qn("w:fldCharType"), "separate")
    run_._r.append(fld_char)
    run_.add_text("")
    fld_char = OxmlElement("w:fldChar")
    fld_char.set(qn("w:fldCharType"), "end")
    run_._r.append(fld_char)


def add_page_number(section) -> None:
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("Стр. ")
    add_field(p, "PAGE")


class ReportBuilder:
    def __init__(self, data: dict):
        self.data = data
        self.doc = Document()
        self.figure_no = 0
        self.table_no = 0
        self.section_no = 0
        self.sub_no = 0
        self.sub2_no = 0

    def configure(self) -> None:
        sec = self.doc.sections[0]
        sec.top_margin = Cm(2)
        sec.bottom_margin = Cm(2)
        sec.left_margin = Cm(3)
        sec.right_margin = Cm(1.5)
        add_page_number(sec)
        styles = self.doc.styles
        normal = styles["Normal"]
        normal.font.name = "Times New Roman"
        normal.font.size = Pt(14)
        normal.paragraph_format.first_line_indent = Cm(1.25)
        normal.paragraph_format.line_spacing = 1.5
        normal.paragraph_format.space_after = Pt(6)
        for name, size in [("Heading 1", 16), ("Heading 2", 15), ("Heading 3", 14)]:
            style = styles[name]
            style.font.name = "Times New Roman"
            style.font.size = Pt(size)
            style.font.bold = True
            style.font.color.rgb = RGBColor(0, 0, 0)
            style.paragraph_format.first_line_indent = Cm(0)
            style.paragraph_format.space_before = Pt(12)
            style.paragraph_format.space_after = Pt(8)

    def paragraph(self, text: str, *, bold=False) -> None:
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        r = p.add_run(text)
        r.bold = bold
        r.font.name = "Times New Roman"
        r.font.size = Pt(14)

    def bullets(self, items: list[str]) -> None:
        for item in items:
            p = self.doc.add_paragraph(style=None)
            p.paragraph_format.left_indent = Cm(0.8)
            p.paragraph_format.first_line_indent = Cm(-0.4)
            p.paragraph_format.line_spacing = 1.25
            r = p.add_run("— " + item)
            r.font.name = "Times New Roman"
            r.font.size = Pt(13)

    def heading1(self, title: str) -> None:
        self.section_no += 1
        self.sub_no = 0
        self.sub2_no = 0
        self.doc.add_heading(f"{self.section_no}. {title}", level=1)

    def heading2(self, title: str) -> None:
        self.sub_no += 1
        self.sub2_no = 0
        self.doc.add_heading(f"{self.section_no}.{self.sub_no}. {title}", level=2)

    def heading3(self, title: str) -> None:
        self.sub2_no += 1
        self.doc.add_heading(f"{self.section_no}.{self.sub_no}.{self.sub2_no}. {title}", level=3)

    def fig(self, image: Path, caption: str, width: float = 6.3) -> None:
        self.figure_no += 1
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(str(image), width=Inches(width))
        cap = self.doc.add_paragraph(f"Рисунок {self.figure_no} - {caption}")
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.first_line_indent = Cm(0)
        cap.paragraph_format.keep_together = True

    def titled_table(self, title: str, headers: list[str], rows: list[list[str]], *, font_size=9) -> None:
        self.table_no += 1
        chunk_size = 18 if len(rows) > 22 else len(rows) or 1
        for chunk_index, start in enumerate(range(0, len(rows), chunk_size), 1):
            chunk = rows[start : start + chunk_size]
            suffix = f" (часть {chunk_index})" if len(rows) > chunk_size else ""
            p = self.doc.add_paragraph(f"Таблица {self.table_no} - {title}{suffix}")
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.keep_with_next = True
            image_path = VISUALS / "tables" / f"table_{self.table_no:02d}_{chunk_index:02d}.png"
            save_table_image(image_path, headers, chunk, font_size=max(18, min(24, font_size + 12)))
            img_p = self.doc.add_paragraph()
            img_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            img_p.add_run().add_picture(str(image_path), width=Inches(6.35))
        if not rows:
            p = self.doc.add_paragraph(f"Таблица {self.table_no} - {title}: данных нет")
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Cm(0)

    def code(self, title: str, path: Path, *, limit: int = 70) -> None:
        self.heading3(title)
        text = read_text(path, limit=limit)
        p = self.doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(text)
        r.font.name = "Consolas"
        r.font.size = Pt(8)

    def cover(self) -> None:
        for _ in range(2):
            self.doc.add_paragraph()
        p = self.doc.add_paragraph("Министерство науки и высшего образования Российской Федерации")
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p = self.doc.add_paragraph("Московский государственный технический университет имени Н. Э. Баумана")
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        for _ in range(5):
            self.doc.add_paragraph()
        p = self.doc.add_paragraph("ПОЯСНИТЕЛЬНАЯ ЗАПИСКА")
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.runs[0].bold = True
        p.paragraph_format.first_line_indent = Cm(0)
        p = self.doc.add_paragraph("к курсовой работе по дисциплине «Базы данных»")
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p = self.doc.add_paragraph("«Разработка защищённой системы базы данных для интернет-провайдера ISPNet Control»")
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.runs[0].bold = True
        for _ in range(6):
            self.doc.add_paragraph()
        for label in ["Студент", "Группа", "Руководитель"]:
            p = self.doc.add_paragraph(f"{label}: ____________________________")
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            p.paragraph_format.first_line_indent = Cm(0)
        for _ in range(5):
            self.doc.add_paragraph()
        p = self.doc.add_paragraph("Москва, 2026")
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        self.doc.add_page_break()

    def front_matter(self) -> None:
        self.doc.add_heading("Реферат", level=1)
        self.paragraph(
            "Пояснительная записка описывает проект ISPNet Control: full-stack систему для интернет-провайдера с публичным сайтом, "
            "внутренним кабинетом сотрудников, личным кабинетом абонента, backend API и реляционной базой данных PostgreSQL. "
            "В работе рассматриваются предметная область, структура базы данных, backend и frontend, сценарии запуска, механизмы "
            "авторизации, аудит, тестирование, демонстрационные данные и подготовка комплекта к защите."
        )
        self.paragraph(
            "Фактическая проверка проекта выполнена 19.05.2026 через scripts/full_check.ps1. По результатам проверки контейнеры "
            "PostgreSQL, backend и frontend запускаются, SQL-слой применяется, API и frontend-маршруты отвечают, backend-тесты "
            "проходят с результатом 5 passed, 1 warning. Предупреждение относится к зависимости passlib/crypt и не блокирует работу проекта."
        )
        self.titled_table(
            "Ключевые числовые показатели проекта",
            ["Показатель", "Значение"],
            [
                ["Схемы в PostgreSQL", self.data["db_summary"].get("schemas", "")],
                ["Прикладные таблицы", self.data["db_summary"].get("tables", "")],
                ["Внешние ключи", self.data["db_summary"].get("foreign_keys", "")],
                ["Проектные функции", self.data["db_summary"].get("functions", "")],
                ["Процедуры", self.data["db_summary"].get("procedures", "")],
                ["Триггеры", self.data["db_summary"].get("triggers", "")],
                ["Представления", self.data["db_summary"].get("views", "")],
                ["Backend API endpoints", str(len(self.data["routes"]))],
                ["Frontend pages", str(len(self.data["frontend_pages"]))],
            ],
            font_size=10,
        )
        self.doc.add_page_break()
        self.doc.add_heading("Содержание", level=1)
        p = self.doc.add_paragraph()
        add_field(p, 'TOC \\o "1-3" \\h \\z \\u')
        self.doc.add_page_break()

    def build(self) -> Document:
        self.configure()
        self.cover()
        self.front_matter()

        self.heading1("Введение")
        self.paragraph(
            "ISPNet Control разработан как учебный, но технически цельный проект для демонстрации базы данных интернет-провайдера. "
            "В отличие от простого CRUD-приложения, здесь показан связанный контур: публичная заявка на подключение попадает в CRM, "
            "клиент связан с договором и лицевым счётом, биллинг формирует счета и платежи, поддержка ведёт обращения и SLA, NOC "
            "хранит сетевые узлы и подключения, а аудит фиксирует изменения в прикладных сущностях."
        )
        self.paragraph(
            "Главная цель проекта - показать не только таблицы, но и то, как они работают в составе приложения: через API, "
            "пользовательский интерфейс, ролевой доступ, демонстрационные данные и проверочные скрипты. Поэтому в записке отдельно "
            "описаны технология запуска, SQL-структура, интеграционные сценарии, тесты и материалы для защиты."
        )
        self.bullets(
            [
                "объект автоматизации: учет клиентов, договоров, счетов, обращений и сетевых ресурсов провайдера;",
                "основная БД: PostgreSQL 16 с доменными схемами, внешними ключами, индексами, функциями, процедурами, триггерами и views;",
                "backend: FastAPI-приложение с JWT, refresh token, RBAC, SQLAlchemy-моделями и Swagger;",
                "frontend: Next.js 14 с публичными страницами, рабочим кабинетом и порталом абонента;",
                "проверка: Docker Compose, SQL validation, smoke-тесты API/frontend и pytest.",
            ]
        )

        self.heading1("Постановка задачи и предметная область")
        self.heading2("Назначение системы")
        self.paragraph(
            "Система предназначена для демонстрации информационной базы интернет-провайдера. В предметной области есть несколько "
            "связанных групп данных: абоненты, договоры, тарифы, услуги, счета, платежи, обращения в поддержку, сетевые узлы, порты, "
            "аварии, роли пользователей, аудит действий и отчётность. Такая структура позволяет показать нормализованную БД, "
            "межтабличные связи, целостность данных и работу приложения поверх реляционной модели."
        )
        self.heading2("Пользовательские роли")
        self.titled_table(
            "Роли пользователей и демонстрационные сценарии",
            ["Роль", "Логин", "Назначение", "Что показать на защите"],
            [
                ["admin", "admin@isp.local", "Полный доступ к управленческим и контрольным разделам", "dashboard, audit, reports, security"],
                ["operator", "operator@isp.local", "Работа с абонентами, счетами и обращениями", "customers, tickets, billing"],
                ["engineer", "engineer@isp.local", "Работа с сетевой инфраструктурой", "noc, provisioning"],
                ["customer", "ivanov@isp.local", "Личный кабинет абонента", "portal: счета и обращения"],
            ],
            font_size=8,
        )
        self.heading2("Функциональные требования")
        self.bullets(
            [
                "запуск проекта одной командой через Docker Compose;",
                "создание структуры PostgreSQL и заполнение демонстрационными данными через SQL-скрипты;",
                "публичные страницы провайдера и форма заявки на подключение;",
                "личный кабинет сотрудника с разделами CRM, support, billing, NOC, audit, reports;",
                "личный кабинет абонента с просмотром счетов и обращений;",
                "авторизация по JWT, refresh token и проверка ролей на backend;",
                "аудит действий и журнал изменений;",
                "проверочные скрипты, которые можно показать преподавателю.",
            ]
        )

        self.heading1("Используемые технологии")
        self.titled_table(
            "Технологический стек проекта",
            ["Слой", "Технологии", "Почему выбран", "Где используется"],
            [
                ["Frontend", "Next.js 14, React 18, TypeScript", "Маршрутизация, компонентный UI, сборка в контейнере", "frontend/app, frontend/components, frontend/lib/api.ts"],
                ["Backend", "Python, FastAPI, SQLAlchemy, Pydantic", "Быстрый API, OpenAPI/Swagger, typed validation, ORM-модели", "backend/app/main.py, backend/app/api/routes"],
                ["База данных", "PostgreSQL 16", "Реляционная модель, FK, транзакции, функции, триггеры, views", "db/*.sql, контейнер ispnet_pg"],
                ["Безопасность", "JWT, bcrypt, RBAC", "Разделение прав и проверка доступа на API", "auth-схема, app/core/security.py, app/api/deps/auth.py"],
                ["Запуск", "Docker Compose", "Одинаковый запуск backend/frontend/db на рабочей машине", "docker-compose.yml"],
                ["Проверка", "PowerShell/Bash scripts, pytest", "Повторяемая проверка перед защитой", "scripts/full_check.ps1, backend/tests"],
            ],
            font_size=8,
        )
        self.heading2("Интеграция компонентов")
        self.paragraph(
            "Frontend обращается к backend по переменной NEXT_PUBLIC_API_BASE_URL. Backend получает DATABASE_URL из docker-compose.yml "
            "и подключается к PostgreSQL через SQLAlchemy/psycopg. SQL-слой разворачивается отдельными скриптами, что удобно для защиты: "
            "можно сначала показать структуру проекта, затем применить БД, затем открыть Swagger и интерфейс."
        )
        self.fig(VISUALS / "architecture.png", "Общая архитектура и контейнерный контур", width=6.4)

        self.heading1("Архитектура приложения")
        self.heading2("Состав репозитория")
        self.titled_table(
            "Карта основных каталогов",
            ["Путь", "Назначение"],
            [
                ["backend/app", "FastAPI-приложение: настройки, маршруты, модели, схемы, сервисы, middleware"],
                ["frontend/app", "Next.js App Router: публичные, внутренние и detail-страницы"],
                ["frontend/components", "Переиспользуемые компоненты интерфейса: shell, cards, banners, skeletons"],
                ["db", "SQL-слой: схема, seed, расширения, validation, naming layer"],
                ["scripts", "Запуск БД, smoke-проверки, полный full_check"],
                ["docs/screenshots_mono", "Свежие скриншоты интерфейса с localhost:3001"],
                ["report", "РПЗ, презентация, матрица требований, тестирование и подготовка к защите"],
            ],
            font_size=9,
        )
        self.heading2("Поток данных")
        self.paragraph(
            "Типовой end-to-end сценарий начинается с публичной заявки. Пользователь открывает /connect, frontend отправляет "
            "POST-запрос в /api/public/leads, backend валидирует данные и сохраняет запись в crm.lead_request. После этого оператор "
            "видит заявку во внутреннем интерфейсе и может перейти к созданию клиента, договора, лицевого счёта и дальнейшим операциям."
        )
        self.fig(VISUALS / "data_flow.png", "Поток данных от публичной заявки до CRM, биллинга и аудита", width=6.4)
        self.heading2("Сценарии развёртывания")
        self.titled_table(
            "Контейнеры и порты",
            ["Сервис", "Контейнер", "Порт", "Назначение"],
            [
                ["db", "ispnet_pg", "5432", "PostgreSQL 16, база ispdb"],
                ["backend", "ispnet_api", "8000", "FastAPI, Swagger /api/docs"],
                ["frontend", "ispnet_web", "3000, 3001", "Next.js frontend, основной и запасной порт"],
            ],
            font_size=9,
        )

        self.heading1("Backend API")
        self.heading2("Структура backend")
        self.paragraph(
            "Backend построен как FastAPI-приложение. Точка входа находится в backend/app/main.py: там создаётся FastAPI app, "
            "подключаются CORS, RequestContextMiddleware и общий api_router с префиксом /api. Доменные маршруты разделены по файлам: "
            "customers.py, billing.py, tickets.py, noc.py, portal.py, security.py и другим. Такое разделение позволяет быстро показать "
            "преподавателю, где находится логика конкретного раздела."
        )
        route_counts = Counter(r["module"] for r in self.data["routes"])
        self.fig(VISUALS / "api_domains_bar.png", "Распределение API endpoint по backend-модулям", width=6.4)
        self.titled_table(
            "Основные backend-модули",
            ["Модуль", "Endpoint", "Назначение"],
            [[module, str(count), self.module_desc(module)] for module, count in sorted(route_counts.items())],
            font_size=8,
        )
        self.heading2("API endpoint")
        self.paragraph(
            "Всего в backend обнаружено 63 endpoint. В таблице приведены маршруты, которые попадают в OpenAPI/Swagger и используются "
            "frontend-страницами или smoke-проверками."
        )
        self.titled_table(
            "Список API endpoint",
            ["Метод", "Маршрут", "Модуль", "Файл"],
            [[r["method"], r["path"], r["module"], r["file"]] for r in self.data["routes"]],
            font_size=7,
        )
        self.heading2("Авторизация и RBAC")
        self.paragraph(
            "Пользователь входит через /api/auth/login. Backend проверяет пароль через passlib/bcrypt, записывает попытку входа, "
            "создаёт access token и refresh token. Access token содержит issuer, audience, subject, список ролей, время выпуска и "
            "время истечения. Защищённые маршруты используют зависимость get_current_user и require_roles."
        )
        self.fig(VISUALS / "security_flow.png", "Схема авторизации, RBAC и аудита", width=6.4)
        self.fig(VISUALS / "rbac_matrix.png", "Роли и количество разрешений", width=6.2)

        self.heading1("Frontend")
        self.heading2("Структура интерфейса")
        self.paragraph(
            "Frontend собран на Next.js App Router. Публичный слой включает главную страницу, тарифы, покрытие и форму подключения. "
            "Внутренний слой включает dashboard, CRM, обращения, биллинг, NOC, аудит, отчёты, безопасность, governance, risk, quality и SRE. "
            "Компоненты LayoutShell, Sidebar, AuthGate, DataPanel, StatCard и ErrorBanner задают общий каркас и обработку состояний."
        )
        self.titled_table(
            "Frontend-страницы",
            ["Route", "Файл", "Назначение/заголовок"],
            [[p["route"], p["file"], p["title"] or self.frontend_desc(p["route"])] for p in self.data["frontend_pages"]],
            font_size=7,
        )
        self.heading2("Свежие скриншоты интерфейса")
        self.paragraph(
            "Скриншоты сняты с реально запущенного frontend на localhost:3001. Для внутренних разделов использовались демонстрационные "
            "JWT-токены ролей admin, operator, engineer и customer. Ниже показаны основные экраны, которые удобно распечатать или открыть "
            "на защите."
        )
        for file_name, caption in [
            ("01_public_home_desktop.png", "Публичная главная страница провайдера"),
            ("03_connect_desktop.png", "Форма публичной заявки на подключение"),
            ("07_dashboard_desktop.png", "Dashboard администратора"),
            ("08_customers_desktop.png", "CRM: список абонентов"),
            ("09_tickets_desktop.png", "Support: очередь обращений и SLA"),
            ("10_billing_desktop.png", "Биллинг: счета и платежи"),
            ("11_noc_desktop.png", "NOC: сетевые узлы"),
            ("12_audit_desktop.png", "Аудит действий"),
            ("14_security_desktop.png", "Security posture"),
            ("15_portal_desktop.png", "Личный кабинет абонента"),
        ]:
            path = SCREENSHOTS / file_name
            if path.exists():
                self.fig(path, caption, width=6.1)

        self.heading1("Архитектура базы данных")
        self.heading2("Общая структура БД")
        summary = self.data["db_summary"]
        self.paragraph(
            f"База данных PostgreSQL разделена на доменные схемы. В рабочей БД обнаружено {summary.get('tables')} прикладных таблиц, "
            f"{summary.get('foreign_keys')} внешних ключей, {summary.get('triggers')} триггера, {summary.get('functions')} проектных функций, "
            f"{summary.get('procedures')} процедуры и {summary.get('views')} представлений. Такая структура показывает не одну isolated-таблицу, "
            "а полноценную предметную модель провайдера."
        )
        self.fig(VISUALS / "db_domains_bar.png", "Количество таблиц по доменным схемам", width=6.4)
        self.fig(VISUALS / "key_rows_bar.png", "Наполнение ключевых таблиц демонстрационными данными", width=6.4)
        self.heading2("Назначение доменных схем")
        self.titled_table(
            "Доменные схемы PostgreSQL",
            ["Схема", "Таблиц", "Назначение"],
            [[r["table_schema"], r["tables"], self.schema_desc(r["table_schema"])] for r in self.data["schema_counts"]],
            font_size=8,
        )
        self.heading2("Ключевые таблицы")
        grouped: dict[tuple[str, str], list[str]] = {}
        for row in self.data["selected_columns"]:
            key = (row["table_schema"], row["table_name"])
            grouped.setdefault(key, []).append(f"{row['column_name']} ({row['data_type']}, {'NULL' if row['is_nullable']=='YES' else 'NOT NULL'})")
        table_rows = []
        for (schema, table), cols in grouped.items():
            table_rows.append([f"{schema}.{table}", self.table_desc(schema, table), "; ".join(cols[:7]) + ("; ..." if len(cols) > 7 else "")])
        self.titled_table("Описание ключевых таблиц", ["Таблица", "Назначение", "Основные поля"], table_rows, font_size=7)
        self.heading2("Связи и целостность")
        self.paragraph(
            "Целостность данных обеспечивается внешними ключами между доменными сущностями. Например, договор связан с клиентом, "
            "счёт связан с лицевым счётом, платеж связан со счётом и/или лицевым счётом, обращение связано с клиентом, порт связан "
            "с сетевым узлом. На защите полезно показать SQL-файлы db/01_schema.sql, db/04_senior_extensions.sql и db/08_principal_extensions.sql."
        )
        self.titled_table(
            "Примеры внешних ключей",
            ["Таблица", "Поле", "Ссылается на"],
            [[f"{r['table_schema']}.{r['table_name']}", r["column_name"], f"{r['foreign_table_schema']}.{r['foreign_table_name']}.{r['foreign_column_name']}"] for r in self.data["fk_rows"][:40]],
            font_size=7,
        )
        self.heading2("Функции, процедуры и триггеры")
        self.paragraph(
            "В проекте используются не только таблицы, но и серверная логика PostgreSQL. Функции считают баланс, остаток по счёту, "
            "SLA-риск, состояние SLA и маскируют чувствительные данные. Процедуры генерируют счета, закрывают устаревшие jobs и "
            "эскалируют SLA-нарушения. Триггеры обновляют updated_at, ведут ledger/outbox и пишут аудит."
        )
        self.titled_table(
            "Проектные функции и процедуры PostgreSQL",
            ["Схема", "Имя", "Тип", "Назначение"],
            [[r["schema_name"], r["proname"], r["kind"], self.routine_desc(r["proname"])] for r in self.data["routines"]],
            font_size=8,
        )

        self.heading1("Отчётность, governance, risk и SRE")
        self.heading2("Dashboard и метрики")
        self.titled_table(
            "Метрики principal dashboard",
            ["Метрика", "Значение", "Как интерпретировать"],
            [[r["metric"], r["value"], self.metric_desc(r["metric"])] for r in self.data["dashboard"]],
            font_size=8,
        )
        self.heading2("Каталог данных")
        self.titled_table(
            "Data catalog",
            ["Схема", "Объект", "Класс данных", "Политика"],
            [[r["schema_name"], r["object_name"], r["classification"], r["policy_code"]] for r in self.data["data_catalog"]],
            font_size=8,
        )
        self.heading2("Risk matrix")
        self.titled_table(
            "Риски и контролирующие меры",
            ["Risk", "Impact", "Likelihood", "Status", "Control", "Implementation"],
            [[r["risk_code"], r["impact"], r["likelihood"], r["status"], r["control_code"], r["implementation_status"]] for r in self.data["risk_matrix"]],
            font_size=8,
        )
        self.heading2("Readiness gates")
        self.titled_table(
            "Release readiness",
            ["Layer", "Total", "Passed", "Failed", "Warning", "Not run", "Readiness"],
            [[r["layer"], r["total_gates"], r["passed_gates"], r["failed_gates"], r["warning_gates"], r["not_run_gates"], r["readiness"]] for r in self.data["release"]],
            font_size=8,
        )

        self.heading1("Интеграционные сценарии")
        self.heading2("Публичная заявка на подключение")
        self.paragraph(
            "Сценарий начинается на странице /connect. Пользователь заполняет форму, frontend отправляет JSON в /api/public/leads. "
            "Backend сохраняет заявку в crm.lead_request, после чего она участвует в public funnel и может быть обработана оператором. "
            "Этот сценарий показывает связь UI, API, БД и отчётности."
        )
        self.heading2("Биллинг")
        self.paragraph(
            "Биллинг связывает договор, тариф, лицевой счёт, счёт, строки счёта и платежи. Для расчёта баланса используется функция "
            "billing.fn_account_balance, для остатка по счёту - billing.fn_invoice_outstanding, а ledger_entry хранит финансовые события. "
            "Это удобно показывать как пример серверной логики в PostgreSQL."
        )
        self.heading2("Support и SLA")
        self.paragraph(
            "Обращения support.ticket имеют статусы, приоритеты, комментарии и события. Функции support.fn_sla_risk_score и "
            "support.fn_ticket_sla_state помогают строить SLA-контроль. Представление support.v_sla_control_tower выводит очередь "
            "обращений с оценкой риска."
        )
        self.heading2("NOC и влияние на клиентов")
        self.paragraph(
            "Сетевой контур хранит network_node, device_port, connection и outage. Представление noc.v_customer_impact_map связывает "
            "инфраструктурные проблемы с затронутыми подключениями, клиентами и открытыми обращениями. Это расширяет проект за пределы "
            "обычной CRM и показывает предметную специфику провайдера."
        )

        self.heading1("Безопасность")
        self.paragraph(
            "Проект не заявляет промышленный уровень безопасности, но содержит основные механизмы, которые можно показать в курсовой: "
            "хеширование паролей bcrypt, JWT access token, refresh token с хешем в БД, роли и разрешения, проверка доступа на backend, "
            "CORS-настройки, аудит действий и разделение публичных/внутренних endpoint."
        )
        self.bullets(
            [
                "пароли не хранятся в открытом виде, учебные пароли восстанавливаются через db/11_fix_passwords.sql;",
                "refresh token хранится в БД как SHA-256 hash, при refresh старый token отзывается;",
                "защищённые маршруты используют HTTP Bearer и require_roles;",
                "backend записывает app.user_id в PostgreSQL session, чтобы DB-триггеры могли поставить actor;",
                "страница /audit и таблица audit.audit_log дают проверяемый журнал изменений;",
                "раздел /security показывает матрицу ролей, контроль ввода и состояние защитных механизмов БД.",
            ]
        )

        self.heading2("Защита от SQL-инъекций")
        self.paragraph(
            "Пользовательские значения не склеиваются с SQL-строкой как исполняемый фрагмент. В backend используются Pydantic-схемы "
            "для входных JSON-данных, SQLAlchemy ORM/select для типовых операций и SQLAlchemy text(...) с bind-параметрами для SQL-запросов "
            "к представлениям и процедурам PostgreSQL. Поэтому строка вида ' OR 1=1 -- или DROP TABLE попадает в БД как значение поля, "
            "а не как часть SQL-команды."
        )
        self.titled_table(
            "Проверка SQL injection",
            ["Проверка", "Payload", "Фактический результат", "Статус"],
            [
                ["Авторизация", "admin@isp.local' OR '1'='1' --", "HTTP 401, access_token не выдан", "PASS"],
                ["Поиск абонентов", "' OR 1=1 --", "HTTP 200, payload обработан как строка поиска, total=0", "PASS"],
                ["Публичная заявка", "Ivan'); DROP TABLE crm.customer; --", "HTTP 201, строка сохранена как данные, crm.customer не удалена", "PASS"],
            ],
            font_size=8,
        )
        self.paragraph(
            "Проверка выполнена 19.05.2026 командой scripts/security_sql_injection_check.ps1. Скрипт обращается к реальному localhost API, "
            "проверяет HTTP-статусы, получает контрольный JWT для защищённого поиска и после payload с DROP TABLE проверяет существование "
            "таблиц crm.customer и crm.lead_request в PostgreSQL."
        )
        self.fig(ROOT / "docs" / "security" / "sql_injection_check_evidence.png", "Результат проверки SQL injection на локальном API", width=6.4)
        self.paragraph(
            "Дополнительно тот же payload был отправлен через Burp Suite Community. В Proxy HTTP history выбран запрос POST /api/auth/login: "
            "в теле запроса видна строка admin@isp.local' OR '1'='1' --, а в ответе сервера зафиксирован HTTP 401 Unauthorized с сообщением "
            "Invalid credentials. Это подтверждает, что обход авторизации через SQL injection не сработал и access token не был выдан."
        )
        self.fig(ROOT / "docs" / "security" / "burp_sql_injection_http_history_cropped.png", "Проверка SQL injection через Burp Suite: запрос отклонён сервером", width=6.4)

        self.heading1("Тестирование")
        self.paragraph(
            "Проверка выполнялась не вручную по отдельным пунктам, а через общий сценарий scripts/full_check.ps1. Он поднимает Docker Compose, "
            "применяет SQL-слой, запускает smoke-проверки API, маршрутов, frontend-страниц, backend compileall и pytest. Такой сценарий "
            "удобно показывать перед защитой: команда одна, результат понятный."
        )
        self.fig(VISUALS / "test_pipeline.png", "Этапы полного сценария проверки", width=6.4)
        self.titled_table(
            "Фактические проверки",
            ["ID", "Проверка", "Фактический результат", "Статус"],
            [
                ["T-01", "Docker Compose build/up", "PostgreSQL, backend и frontend собраны/запущены", "PASS"],
                ["T-02", "SQL apply/validation", "Схемы, таблицы, данные и validation-views применены", "PASS"],
                ["T-03", "API smoke", "health, auth, customers, tickets, billing, NOC, portal", "PASS"],
                ["T-04", "Route/RBAC smoke", "ключевые endpoint отвечают 200/201, роли проверены", "PASS"],
                ["T-05", "Frontend smoke", "публичные, внутренние и detail routes открываются", "PASS"],
                ["T-06", "Backend pytest", "5 passed, 1 warning", "PASS"],
                ["T-07", "SQL injection check", "логин не обходит авторизацию, DROP TABLE payload не исполняется", "PASS"],
                ["T-08", "Logs quick scan", "фатальные ошибки в свежих логах не найдены", "PASS"],
            ],
            font_size=8,
        )
        self.paragraph(
            "Единственное предупреждение в pytest относится к deprecation warning внутри passlib: модуль crypt будет удалён в Python 3.13. "
            "На текущей версии контейнера Python 3.12 это не ломает проект, но как развитие можно обновить библиотеку или схему хеширования."
        )

        self.heading1("Матрица соответствия требованиям")
        self.titled_table(
            "Соответствие требованиям курсового проекта",
            ["ID", "Требование", "Где реализовано", "Подтверждение", "Статус"],
            [
                ["REQ-01", "Предметная БД", "db/*.sql", "48 таблиц, доменные схемы", "выполнено"],
                ["REQ-02", "Связи и целостность", "CREATE TABLE/FK", "59 внешних ключей", "выполнено"],
                ["REQ-03", "Индексы", "db/*.sql", "индексы PostgreSQL по PK/FK/поиску", "выполнено"],
                ["REQ-04", "Функции/процедуры/триггеры", "db/01,04,08_*.sql", "12 функций, 3 процедуры, 23 триггера", "выполнено"],
                ["REQ-05", "CRUD/API", "backend/app/api/routes", "63 endpoint", "выполнено"],
                ["REQ-06", "Интерфейс", "frontend/app", "25 страниц, свежие скриншоты", "выполнено"],
                ["REQ-07", "Роли и безопасность", "auth, deps/auth.py, security_sql_injection_check.ps1", "JWT, RBAC, параметризованные SQL-запросы, SQLi-check", "выполнено"],
                ["REQ-08", "Тестирование", "scripts/full_check.ps1", "FULL CHECK OK, 5 passed", "выполнено"],
                ["REQ-09", "Документация", "report, README", "РПЗ, презентация, тест-отчёт", "выполнено"],
            ],
            font_size=7,
        )

        self.heading1("Инструкция запуска и демонстрации")
        self.heading2("Запуск на Windows")
        self.paragraph("В PowerShell из корня проекта выполнить:")
        self.add_command("docker compose up -d --build")
        self.add_command("powershell -NoProfile -ExecutionPolicy Bypass -File .\\scripts\\apply_db.ps1")
        self.add_command("powershell -NoProfile -ExecutionPolicy Bypass -File .\\scripts\\full_check.ps1")
        self.paragraph(
            "После запуска открыть http://localhost:3001 для frontend и http://localhost:8000/api/docs для Swagger. Если порт 3001 занят, "
            "можно открыть http://localhost:3000, так как compose публикует оба порта на один frontend-контейнер."
        )
        self.heading2("Что показывать преподавателю")
        self.bullets(
            [
                "главную страницу, тарифы и форму /connect;",
                "login под ролями admin/operator/engineer/customer;",
                "dashboard, customers, tickets, billing, noc, audit;",
                "Swagger /api/docs и несколько endpoint;",
                "SQL-файлы db/01_schema.sql, db/04_senior_extensions.sql, db/08_principal_extensions.sql;",
                "scripts/full_check.ps1 с финальным FULL CHECK OK;",
                "scripts/security_sql_injection_check.ps1 и результат проверки SQL injection;",
                "эту РПЗ, матрицу требований и презентацию.",
            ]
        )

        self.heading1("Ограничения и направления развития")
        self.paragraph(
            "Проект сделан как курсовая демонстрация. Он показывает архитектуру и предметную модель, но не должен восприниматься как "
            "готовая промышленная OSS/BSS-система провайдера. Для промышленной эксплуатации потребовались бы миграции через Alembic, "
            "отдельный secret management, HTTPS, rate limiting, расширенный журнал безопасности, резервное копирование, мониторинг, "
            "интеграция с RADIUS/BRAS, биллинговые регламенты и полноценные e2e-тесты."
        )
        self.bullets(
            [
                "добавить Alembic-миграции вместо последовательного применения SQL-файлов;",
                "вынести JWT_SECRET и пароли в secret manager;",
                "добавить Playwright e2e-тесты для основных пользовательских сценариев;",
                "подключить мониторинг Prometheus/Grafana и централизованные логи;",
                "расширить NOC-модель до real equipment inventory и схемы адресного пространства;",
                "добавить экспорт счетов и отчётов в PDF/XLSX.",
            ]
        )

        self.heading1("Заключение")
        self.paragraph(
            "В результате подготовлен работающий full-stack проект ISPNet Control. Он включает PostgreSQL-базу с доменными схемами, "
            "backend API на FastAPI, frontend на Next.js, ролевую модель, аудит, демонстрационные данные, SQL-валидацию и проверочные "
            "скрипты. Проект можно запустить локально через Docker Compose, проверить через scripts/full_check.ps1 и показать на защите "
            "через интерфейс, Swagger, SQL-файлы и финальную презентацию."
        )
        self.paragraph(
            "Главная ценность проекта для курсовой работы - связность. Таблицы не существуют отдельно от приложения: они используются "
            "в API, в интерфейсе, в отчётах, в проверках и в демонстрационном сценарии. Это позволяет уверенно объяснить, зачем нужны "
            "ключи, связи, индексы, триггеры, функции и роли, а также показать результат преподавателю без ручной пересборки окружения."
        )

        self.heading1("Список источников")
        refs = [
            "PostgreSQL Global Development Group. PostgreSQL 16 Documentation. URL: https://www.postgresql.org/docs/16/.",
            "FastAPI Documentation. URL: https://fastapi.tiangolo.com/.",
            "SQLAlchemy 2.0 Documentation. URL: https://docs.sqlalchemy.org/en/20/.",
            "Next.js Documentation. URL: https://nextjs.org/docs.",
            "React Documentation. URL: https://react.dev/.",
            "Docker Docs. Compose file reference. URL: https://docs.docker.com/compose/.",
            "ГОСТ 7.32-2017. Отчёт о научно-исследовательской работе. Структура и правила оформления.",
            "ГОСТ Р 7.0.100-2018. Библиографическая запись. Библиографическое описание.",
        ]
        for i, ref in enumerate(refs, 1):
            p = self.doc.add_paragraph(f"{i}. {ref}")
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.line_spacing = 1.15

        self.heading1("Приложение А. Фрагменты исходного кода")
        self.code("Точка входа backend: backend/app/main.py", ROOT / "backend/app/main.py", limit=60)
        self.code("Маршрутизация API: backend/app/api/router.py", ROOT / "backend/app/api/router.py", limit=80)
        self.code("JWT и хеширование: backend/app/core/security.py", ROOT / "backend/app/core/security.py", limit=90)
        self.code("RBAC dependency: backend/app/api/deps/auth.py", ROOT / "backend/app/api/deps/auth.py", limit=90)
        self.code("Проверка SQL injection: scripts/security_sql_injection_check.ps1", ROOT / "scripts/security_sql_injection_check.ps1", limit=130)
        self.code("Запрос для Burp Repeater: docs/security/burp_repeater_sql_injection_login.http", ROOT / "docs/security/burp_repeater_sql_injection_login.http", limit=40)
        self.code("Docker Compose: docker-compose.yml", ROOT / "docker-compose.yml", limit=90)
        self.code("Полная проверка: scripts/full_check.ps1", ROOT / "scripts/full_check.ps1", limit=90)
        self.code("Фрагмент SQL-схемы: db/01_schema.sql", ROOT / "db/01_schema.sql", limit=120)

        self.heading1("Приложение Б. Файлы финального комплекта")
        final_files = [
            "README.md",
            "report/Пояснительная_записка_ISPNet_Control_ULTRA.docx",
            "report/Пояснительная_записка_ISPNet_Control_ULTRA.pdf",
            "report/ISPNet_Control_MAX.pptx",
            "report/Тестирование_проекта_ISPNet_Control.md",
            "report/Матрица_соответствия_требованиям_ISPNet_Control.md",
            "report/Подготовка_к_защите_ISPNet_Control.md",
            "docs/screenshots_mono/*.png",
            "docs/security/sql_injection_check_output.txt",
            "docs/security/sql_injection_check_evidence.png",
            "docs/security/burp_sql_injection_http_history_cropped.png",
            "docs/security/burp_repeater_sql_injection_login.http",
            "db/*.sql",
            "scripts/full_check.ps1",
            "scripts/security_sql_injection_check.ps1",
        ]
        for item in final_files:
            self.bullets([item])
        return self.doc

    def add_command(self, cmd: str) -> None:
        p = self.doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.left_indent = Cm(0.8)
        r = p.add_run(cmd)
        r.font.name = "Consolas"
        r.font.size = Pt(10)

    @staticmethod
    def schema_desc(schema: str) -> str:
        return {
            "auth": "пользователи, роли, разрешения, refresh token и попытки входа",
            "crm": "клиенты, договоры, подключения и публичные заявки",
            "billing": "лицевые счета, тарифы, услуги, счета, платежи и ledger",
            "support": "обращения, комментарии, события и SLA",
            "noc": "сетевые узлы, порты, соединения, аварии и provisioning",
            "governance": "каталог данных, классификация и политики хранения",
            "risk": "реестр рисков и связи с контролями безопасности",
            "ops": "операционные jobs и change requests",
            "sre": "runbooks и postmortems",
            "audit": "журнал действий и изменений",
            "notification": "outbox-события",
            "qa": "quality gates и готовность релиза",
        }.get(schema, "служебные или отчётные объекты проекта")

    @staticmethod
    def table_desc(schema: str, table: str) -> str:
        return {
            ("auth", "user_account"): "учётные записи пользователей системы",
            ("auth", "role"): "роли доступа",
            ("auth", "permission"): "атомарные разрешения",
            ("auth", "role_permission"): "связь ролей и разрешений",
            ("crm", "customer"): "карточки абонентов",
            ("crm", "contract"): "договоры с абонентами",
            ("crm", "lead_request"): "публичные заявки на подключение",
            ("billing", "account"): "лицевые счета клиентов",
            ("billing", "invoice"): "счета на оплату",
            ("billing", "payment"): "платежи",
            ("billing", "tariff"): "тарифные планы",
            ("support", "ticket"): "обращения и инциденты",
            ("support", "ticket_comment"): "комментарии к обращениям",
            ("noc", "network_node"): "сетевые узлы",
            ("noc", "device_port"): "порты оборудования",
            ("noc", "connection"): "сетевые соединения",
            ("audit", "audit_log"): "аудит действий",
            ("notification", "outbox_event"): "события для отправки",
            ("governance", "data_asset"): "каталог объектов данных",
            ("risk", "risk_register"): "реестр рисков",
            ("qa", "quality_gate"): "контрольные точки качества",
            ("sre", "runbook"): "эксплуатационные инструкции",
        }.get((schema, table), "прикладная таблица проекта")

    @staticmethod
    def routine_desc(name: str) -> str:
        return {
            "fn_account_balance": "расчёт баланса лицевого счёта",
            "fn_invoice_outstanding": "остаток по счёту",
            "trg_invoice_ledger": "запись ledger-события при счёте",
            "trg_payment_ledger": "запись ledger-события при платеже",
            "fn_mask_phone": "маскирование телефона для governance",
            "fn_sla_risk_score": "численная оценка SLA-риска",
            "fn_ticket_sla_state": "состояние SLA обращения",
            "trg_ticket_comment_outbox": "outbox-событие при комментарии",
            "trg_ticket_event_on_update": "событие при изменении обращения",
            "actor_user_id": "получение текущего actor из PostgreSQL session",
            "audit_row_change": "универсальная запись аудита изменений",
            "set_updated_at": "автоматическое обновление updated_at",
            "sp_generate_invoices": "генерация счетов",
            "sp_close_stale_jobs": "закрытие зависших jobs",
            "sp_escalate_sla_breaches": "эскалация нарушений SLA",
        }.get(name, "серверная логика PostgreSQL")

    @staticmethod
    def module_desc(module: str) -> str:
        return {
            "auth": "вход, refresh, профиль пользователя",
            "public": "публичные тарифы и заявки",
            "customers": "CRM-клиенты",
            "contracts": "договоры и подключения",
            "billing": "счета, платежи, тарифы, услуги",
            "tickets": "обращения, комментарии, статусы",
            "noc": "сетевые узлы, порты, аварии",
            "portal": "кабинет абонента",
            "audit": "журнал аудита",
            "reports": "dashboard и аналитические выборки",
            "security": "разрешения и posture",
            "governance": "каталог данных и naming audit",
            "risk": "риски и контроли",
            "quality": "quality gates",
            "sre": "runbooks и impact",
            "ops": "операционные jobs и changes",
            "provisioning": "tasks и topology",
            "notifications": "outbox",
            "health": "healthcheck",
        }.get(module, "API-модуль")

    @staticmethod
    def frontend_desc(route: str) -> str:
        return {
            "/": "публичная главная страница",
            "/tariffs": "тарифы",
            "/coverage": "зона покрытия",
            "/connect": "заявка на подключение",
            "/login": "вход",
            "/dashboard": "операционный dashboard",
            "/customers": "CRM",
            "/tickets": "обращения",
            "/billing": "биллинг",
            "/noc": "NOC",
            "/audit": "аудит",
            "/reports": "отчёты",
            "/security": "безопасность",
            "/portal": "кабинет абонента",
        }.get(route, "страница интерфейса")

    @staticmethod
    def metric_desc(metric: str) -> str:
        return {
            "active_connections": "активные подключения в демонстрационном контуре",
            "customers_total": "всего клиентов в CRM",
            "monthly_revenue": "условная месячная выручка по demo-данным",
            "open_risks": "открытые риски",
            "open_tickets": "открытые обращения",
            "outbox_backlog": "очередь исходящих событий",
            "release_blockers": "блокирующие quality gates",
        }.get(metric, "показатель отчётности")


def build_visuals(data: dict) -> None:
    VISUALS.mkdir(parents=True, exist_ok=True)
    save_architecture(VISUALS / "architecture.png")
    save_flow(VISUALS / "data_flow.png")
    save_security(VISUALS / "security_flow.png")
    save_bar_chart(
        VISUALS / "db_domains_bar.png",
        "Таблицы по схемам PostgreSQL",
        [(r["table_schema"], int(r["tables"])) for r in data["schema_counts"]],
        xlabel="доменные схемы прикладной БД",
    )
    save_bar_chart(
        VISUALS / "key_rows_bar.png",
        "Наполнение ключевых таблиц",
        [(f"{r['schema_name']}.{r['table_name']}", int(r["row_count"])) for r in data["row_counts"]],
        xlabel="фактические строки после последнего запуска/проверок",
    )
    route_counts = Counter(r["module"] for r in data["routes"])
    save_bar_chart(
        VISUALS / "api_domains_bar.png",
        "Endpoint по backend-модулям",
        sorted(route_counts.items(), key=lambda x: (-x[1], x[0])),
        xlabel="63 endpoint с учётом /api-префикса",
    )
    save_rbac(VISUALS / "rbac_matrix.png", data["role_counts"])

    im = Image.new("RGB", (1800, 760), "#ffffff")
    d = ImageDraw.Draw(im)
    d.text((60, 45), "Сценарий scripts/full_check.ps1", font=font(40, True), fill="#111111")
    steps = [
        "compose build/up",
        "apply_db",
        "API smoke",
        "RBAC routes",
        "frontend smoke",
        "compileall",
        "pytest",
        "logs scan",
    ]
    x = 80
    for i, step in enumerate(steps, 1):
        draw_box(d, (x, 240, x + 185, 390), f"{i}", [step], fill="#f8f8f8")
        if i < len(steps):
            arrow(d, (x + 185, 315), (x + 225, 315))
        x += 210
    d.text((80, 520), "Фактический итог последней полной проверки: FULL CHECK OK, backend pytest: 5 passed, 1 warning.", font=font(24, True), fill="#111111")
    (VISUALS / "test_pipeline.png").parent.mkdir(parents=True, exist_ok=True)
    im.save(VISUALS / "test_pipeline.png")


def main() -> None:
    REPORT.mkdir(parents=True, exist_ok=True)
    ensure_runtime()
    data = collect_data()
    build_visuals(data)
    builder = ReportBuilder(data)
    doc = builder.build()
    doc.save(OUT_DOCX)
    (ROOT / OUT_DOCX.name).write_bytes(OUT_DOCX.read_bytes())
    print(json.dumps({"docx": str(OUT_DOCX), "visuals": str(VISUALS), "routes": len(data["routes"])}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
