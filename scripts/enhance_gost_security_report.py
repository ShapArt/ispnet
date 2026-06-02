# -*- coding: utf-8 -*-
from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "report"
SECURITY = ROOT / "docs" / "security"
SCREENS = ROOT / "docs" / "screenshots_mono"


def find_base_doc() -> Path:
    docs = sorted(REPORT.glob("*ГОСТ.docx"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not docs:
        raise FileNotFoundError("ГОСТ-DOCX not found in report/")
    return docs[0]


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=80, start=80, bottom=80, end=80) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for m, v in [("top", top), ("start", start), ("bottom", bottom), ("end", end)]:
        node = tc_mar.find(qn(f"w:{m}"))
        if node is None:
            node = OxmlElement(f"w:{m}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(v))
        node.set(qn("w:type"), "dxa")


def set_table_font(table, size: int = 9) -> None:
    for row in table.rows:
        for cell in row.cells:
            set_cell_margins(cell)
            for p in cell.paragraphs:
                p.paragraph_format.first_line_indent = Cm(0)
                p.paragraph_format.line_spacing = 1.0
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                for run in p.runs:
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(size)


def normalize_document(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.paragraph_format.first_line_indent = Cm(1.25)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for section in doc.sections:
        # Section 0 is the main A4 portrait text block. Landscape sections are kept for existing ER diagrams.
        if section.page_width.cm < section.page_height.cm:
            section.top_margin = Cm(2)
            section.bottom_margin = Cm(2)
            section.left_margin = Cm(3)
            section.right_margin = Cm(1)


def style_paragraph(p, *, body: bool = True, center: bool = False, no_indent: bool = False) -> None:
    if center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif body:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if no_indent:
        p.paragraph_format.first_line_indent = Cm(0)
    elif body:
        p.paragraph_format.first_line_indent = Cm(1.25)
    p.paragraph_format.line_spacing = 1.5 if body else 1.0
    for run in p.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)


def add_caption(marker, text: str) -> None:
    p = marker.insert_paragraph_before(text)
    style_paragraph(p, body=False, center=True, no_indent=True)
    p.paragraph_format.space_after = Pt(6)


def add_body(marker, text: str) -> None:
    p = marker.insert_paragraph_before(text)
    style_paragraph(p)
    p.paragraph_format.space_after = Pt(6)


def add_heading(marker, text: str, level: int) -> None:
    p = marker.insert_paragraph_before(text)
    p.style = f"Heading {level}"
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(12 if level == 1 else 6)
    p.paragraph_format.space_after = Pt(6)
    for run in p.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(14 if level == 1 else 13)
        run.font.bold = True


def add_page_break(marker) -> None:
    p = marker.insert_paragraph_before()
    p.paragraph_format.first_line_indent = Cm(0)
    p.add_run().add_break(WD_BREAK.PAGE)


def add_picture(marker, image_path: Path, caption: str, fig_no: int, *, width: float = 6.35) -> int:
    if not image_path.exists():
        add_body(marker, f"Файл рисунка не найден: {image_path.relative_to(ROOT)}")
        return fig_no
    p = marker.insert_paragraph_before()
    p.paragraph_format.first_line_indent = Cm(0)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    p.add_run().add_picture(str(image_path), width=Inches(width))
    add_caption(marker, f"Рисунок {fig_no} — {caption}")
    return fig_no + 1


def add_table_before(marker, doc: Document, caption: str, table_no: int, headers: list[str], rows: list[list[str]]) -> int:
    add_caption(marker, f"Таблица {table_no} — {caption}")
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = h
        set_cell_shading(cell, "E8E8E8")
        for p in cell.paragraphs:
            for run in p.runs:
                run.bold = True
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = value
    set_table_font(table, size=9)
    marker._p.addprevious(table._tbl)
    p = marker.insert_paragraph_before()
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.first_line_indent = Cm(0)
    return table_no + 1


def main() -> None:
    base = find_base_doc()
    out = REPORT / "КР_ОПЗБД_ISPNet_Control_ГОСТ_SECURITY_MAX.docx"
    doc = Document(base)
    normalize_document(doc)

    marker = None
    for p in doc.paragraphs:
        if p.text.strip() == "Заключение":
            marker = p
            break
    if marker is None:
        raise RuntimeError("Paragraph 'Заключение' not found")

    evidence_path = SECURITY / "security_defense_evidence.json"
    evidence = json.loads(evidence_path.read_text(encoding="utf-8")) if evidence_path.exists() else {}
    started = evidence.get("started", "2026-05-25")

    fig_no = 25
    table_no = 23

    add_page_break(marker)
    add_heading(marker, "6.4 Демонстрационные экраны пользовательских сценариев", 2)
    add_body(
        marker,
        "После обновления интерфейса были пересняты экраны с реально поднятого frontend "
        "на http://localhost:3001 и backend на http://localhost:8000. Для внутренних разделов "
        "использовались JWT-токены соответствующих ролей: администратор, оператор, инженер и абонент. "
        "Это важно для защиты: скриншоты показывают не статические макеты, а фактическое состояние "
        "страниц после авторизации и обращения к API.",
    )
    screenshots = [
        ("01_public_home_desktop.png", "Главная витрина провайдера: публичный сценарий выбора услуги"),
        ("02_tariffs_desktop.png", "Страница тарифов: выбор тарифного плана перед заявкой"),
        ("03_connect_desktop.png", "Форма подключения: заявка сохраняется в базе и видна оператору"),
        ("04_login_desktop.png", "Авторизация: вход во внутреннюю систему по учетной записи"),
        ("05_dashboard_admin.png", "Рабочее пространство администратора с агрегированными показателями"),
        ("06_customers_operator.png", "CRM оператора: просмотр абонентов и карточек клиентов"),
        ("07_tickets_operator.png", "Обращения: поддержка и обработка заявок абонентов"),
        ("08_billing_operator.png", "Биллинг: начисления, счета и платежные записи"),
        ("09_noc_engineer.png", "NOC: контроль сетевых узлов и состояния инфраструктуры"),
        ("10_audit_admin.png", "Аудит: журнал действий и событий системы"),
        ("11_security_admin.png", "Раздел безопасности: права, проверки и состояние защиты"),
        ("12_portal_customer.png", "Личный кабинет абонента: данные пользователя и его услуги"),
        ("13_public_mobile.png", "Мобильная версия главной страницы"),
        ("14_connect_mobile.png", "Мобильная версия формы подключения"),
    ]
    for file_name, caption in screenshots:
        width = 3.0 if "mobile" in file_name else 6.35
        fig_no = add_picture(marker, SCREENS / file_name, caption, fig_no, width=width)

    add_page_break(marker)
    add_heading(marker, "7 ДОКАЗАТЕЛЬНАЯ ПРОВЕРКА ЗАЩИТЫ БАЗЫ ДАННЫХ", 1)
    add_body(
        marker,
        "В этом разделе собраны не декларативные утверждения, а воспроизводимые доказательства защиты. "
        f"Проверки выполнены {started} на локальном стенде: frontend, FastAPI backend и PostgreSQL "
        "работали в Docker-контейнерах. Полная пересборка docker compose в момент проверки была ограничена "
        "сбоем DNS-доступа к auth.docker.io, поэтому в отчет не записывается ложное утверждение о повторной "
        "пересборке образов. Runtime-проверки API, frontend-маршрутов, pytest, SQL injection, RBAC, "
        "ограничений БД и аудита выполнены по уже поднятому окружению.",
    )

    add_heading(marker, "7.1 Карта механизмов защиты", 2)
    add_body(
        marker,
        "Карта защиты в учебном стенде состоит из нескольких уровней. На уровне хранения пароли лежат "
        "как bcrypt-хеши с индивидуальной солью, а refresh token сохраняется как SHA-256 hash. На уровне "
        "приложения FastAPI проверяет JWT, роли и активность пользователя. На уровне доступа к данным "
        "используются ORM-запросы и параметризованные SQLAlchemy text(..., params), а PostgreSQL дополнительно "
        "контролирует PK, FK, CHECK, UNIQUE и RESTRICT-удаления. На уровне контроля действий ведется "
        "audit.audit_log. На уровне демонстрационного тестирования проверены SQL injection, RBAC 401/403, "
        "целостность БД, аудит и обработка HTML/JS payload как обычных данных.",
    )
    add_body(
        marker,
        "Файлы, на которые можно сослаться на защите: db/01_schema.sql — схема, ограничения и триггеры; "
        "db/11_fix_passwords.sql — генерация bcrypt-хешей; backend/app/core/security.py — JWT и bcrypt; "
        "backend/app/services/auth_service.py — login, refresh rotation и hash refresh token; "
        "backend/app/api/deps/auth.py — получение пользователя и require_roles; "
        "scripts/security_sql_injection_check.ps1 и scripts/build_security_evidence.py — воспроизводимые "
        "проверки устойчивости.",
    )
    fig_no = add_picture(marker, SECURITY / "security_attack_matrix.png", "Сводная матрица проверок устойчивости", fig_no)

    add_heading(marker, "7.2 Хеширование паролей и соль", 2)
    add_body(
        marker,
        "Для учетных записей используется bcrypt-формат вида $2a$<cost>$<salt><hash>. "
        "В строке hash хранится алгоритм, параметр стоимости и соль. Соль у каждого пользователя своя: "
        "это не отдельная общая константа проекта, а часть bcrypt-строки. Поэтому одинаковые пароли при "
        "разной соли дают разные хеши, а восстановить пароль по базе напрямую нельзя. На демонстрационном "
        "стенде стоимость bcrypt равна 06, что видно в hash-строках; для production-режима этот параметр "
        "обычно повышают после оценки времени авторизации.",
    )
    fig_no = add_picture(marker, SECURITY / "security_password_hashes.png", "Проверка bcrypt-хешей и уникальной соли в auth.user_account", fig_no)

    add_heading(marker, "7.3 JWT, refresh token и срок действия сессии", 2)
    add_body(
        marker,
        "После успешной авторизации backend выдает access token и refresh token. Access token подписан "
        "алгоритмом HS256, содержит тип токена, subject пользователя, роли, issuer, audience и срок "
        "действия. Секрет подписи в payload не хранится. Refresh token не записывается в БД открытым "
        "текстом: в auth.refresh_token сохраняется SHA-256 hash, время истечения и признак отзыва. "
        "При обновлении сессии refresh token ротируется, старый помечается revoked.",
    )
    fig_no = add_picture(marker, SECURITY / "security_jwt_refresh.png", "Проверка JWT claims и хранения refresh token как SHA-256 hash", fig_no)

    add_heading(marker, "7.4 Серверное разграничение доступа RBAC", 2)
    add_body(
        marker,
        "Ролевая модель проверяется на backend через dependency require_roles. Это принципиально: "
        "скрытый пункт меню во frontend не считается защитой, потому что API можно вызвать напрямую. "
        "Проверка показывает три граничных случая: отсутствие токена дает 401, роль абонента не может "
        "читать аудит и получает 403, оператор не может выполнять административное удаление.",
    )
    fig_no = add_picture(marker, SECURITY / "security_rbac_403.png", "Проверка 401/403 для закрытых backend endpoint", fig_no)

    add_heading(marker, "7.5 Защита от SQL injection", 2)
    add_body(
        marker,
        "Проверялись три типа инъекционных payload: попытка входа через OR '1'='1', попытка раскрытия "
        "списка клиентов через параметр поиска и попытка выполнить DROP TABLE внутри текстового поля "
        "публичной заявки. Во всех случаях ввод остался данными: токен не выдан, поиск вернул total=0, "
        "таблица crm.customer осталась на месте. Дополнительно тот же login-payload был отправлен через "
        "Burp Proxy, где видно, что ответ сервера — HTTP 401 Unauthorized.",
    )
    fig_no = add_picture(marker, SECURITY / "sql_injection_check_evidence.png", "Автоматическая проверка SQL injection через security_sql_injection_check.ps1", fig_no)
    fig_no = add_picture(marker, SECURITY / "burp_sql_injection_http_history_cropped.png", "Burp Proxy: SQL injection payload получает HTTP 401 Unauthorized", fig_no)

    add_heading(marker, "7.6 Ограничения целостности PostgreSQL", 2)
    add_body(
        marker,
        "Защита не ограничивается приложением. PostgreSQL хранит ограничения предметной области: "
        "первичные и внешние ключи, CHECK-условия, уникальность, индексы и запрет опасного удаления "
        "связанных данных. Контрольная попытка записать отрицательный платеж отклоняется CHECK-ограничением, "
        "а обращение с несуществующим customer_id отклоняется FOREIGN KEY. Это снижает риск повреждения "
        "данных даже при ошибке во внешнем уровне приложения.",
    )
    fig_no = add_picture(marker, SECURITY / "security_db_constraints.png", "PostgreSQL отклоняет нарушение CHECK и FOREIGN KEY", fig_no)

    add_heading(marker, "7.7 Аудит критичных действий", 2)
    add_body(
        marker,
        "В проекте есть журнал audit.audit_log. Часть событий пишет backend через write_audit, а для "
        "ключевых таблиц дополнительно подготовлен триггер util.audit_row_change. В доказательном сценарии "
        "через API создается и изменяется клиентская запись; после этого в audit.audit_log появляются "
        "записи create/update с entity, entity_id, actor_user_id и временем события.",
    )
    fig_no = add_picture(marker, SECURITY / "security_audit_trail.png", "Следы контролируемого API-сценария в audit.audit_log", fig_no)

    add_heading(marker, "7.8 Проверка HTML/JS payload", 2)
    add_body(
        marker,
        "В публичную форму отправлялся payload <script>alert('xss')</script>. Проверка не означает наличие "
        "полноценного WAF или CSP-политики: в проекте это не заявляется. Фактическая защита текущего UI "
        "строится на том, что React выводит строковые значения как текст, а не как исполняемый HTML. "
        "Payload сохраняется в БД как значение поля и не превращается в SQL- или JavaScript-команду.",
    )
    fig_no = add_picture(marker, SECURITY / "security_xss_payload.png", "HTML/JS payload сохранен как строковые данные", fig_no)

    add_heading(marker, "7.9 Честные ограничения текущей реализации", 2)
    add_body(
        marker,
        "В отчете не заявляется промышленная эксплуатационная безопасность сверх того, что реально "
        "реализовано и проверено. В учебной сборке нет внешнего HTTPS-терминирования, WAF, полноценного "
        "secret manager, централизованной SIEM-интеграции, production rate limiting и регламентного "
        "автоматического backup/restore. Эти элементы вынесены в направления развития. Для курсовой работы "
        "проверена именно защищенная БД и приложение вокруг нее: роли, хеширование, токены, параметризованный "
        "доступ к данным, ограничения целостности, аудит и воспроизводимые негативные тесты.",
    )

    doc.save(out)
    print(out)


if __name__ == "__main__":
    main()
