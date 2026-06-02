# -*- coding: utf-8 -*-
from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "report"
SECURITY = ROOT / "docs" / "security"


def add_textbox(slide, x, y, w, h, text, size=20, bold=False, color=(20, 20, 20), align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = "Arial"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor(*color)
    return box


def add_kicker(slide, no: str, label: str) -> None:
    add_textbox(slide, 0.55, 0.33, 0.45, 0.3, no, 12, True, (80, 80, 80))
    add_textbox(slide, 1.0, 0.33, 3.0, 0.3, label.upper(), 12, True, (80, 80, 80))


def add_title(slide, title: str, subtitle: str | None = None) -> None:
    add_textbox(slide, 0.55, 0.75, 8.0, 0.55, title, 25, True)
    if subtitle:
        add_textbox(slide, 0.58, 1.33, 9.6, 0.42, subtitle, 13, False, (70, 70, 70))
    line = slide.shapes.add_shape(1, Inches(0.55), Inches(1.88), Inches(11.9), Inches(0.01))
    line.fill.solid()
    line.fill.fore_color.rgb = RGBColor(20, 20, 20)
    line.line.color.rgb = RGBColor(20, 20, 20)


def fit_picture(slide, image: Path, x, y, max_w, max_h):
    from PIL import Image

    with Image.open(image) as im:
        ratio = min(max_w / im.width, max_h / im.height)
        w = im.width * ratio
        h = im.height * ratio
    return slide.shapes.add_picture(str(image), Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def add_footer(slide, text: str = "ISPNet Control · учебный стенд ИУ8 · PostgreSQL + FastAPI + Next.js") -> None:
    add_textbox(slide, 0.55, 7.05, 11.5, 0.25, text, 8, False, (90, 90, 90))


def add_blank(prs: Presentation):
    layout = prs.slide_layouts[len(prs.slide_layouts) - 1]
    slide = prs.slides.add_slide(layout)
    for shape in list(slide.shapes):
        slide.shapes._spTree.remove(shape._element)
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = RGBColor(255, 255, 255)
    return slide


def main() -> None:
    src = REPORT / "ISPNet_Control.pptx"
    out = REPORT / "ISPNet_Control_SECURITY_MAX.pptx"
    prs = Presentation(src)
    while len(prs.slides) > 10:
        slide_id = prs.slides._sldIdLst[-1]
        rel_id = slide_id.rId
        prs.part.drop_rel(rel_id)
        prs.slides._sldIdLst.remove(slide_id)

    slide = add_blank(prs)
    add_kicker(slide, "10", "security evidence")
    add_title(slide, "Защита показана проверками, а не словами", "SQL injection, RBAC, ограничения PostgreSQL, аудит, JWT и hash-проверки выполнены на localhost-стенде.")
    fit_picture(slide, SECURITY / "security_attack_matrix.png", 0.6, 2.15, 11.9, 4.35)
    add_footer(slide)

    slide = add_blank(prs)
    add_kicker(slide, "11", "passwords and tokens")
    add_title(slide, "Пароли и токены не хранятся открытым текстом", "bcrypt содержит индивидуальную соль; refresh token хранится как SHA-256 hash; JWT несёт роли и срок действия.")
    fit_picture(slide, SECURITY / "security_password_hashes.png", 0.6, 2.15, 5.75, 2.0)
    fit_picture(slide, SECURITY / "security_jwt_refresh.png", 0.6, 4.35, 11.75, 2.2)
    add_footer(slide)

    slide = add_blank(prs)
    add_kicker(slide, "12", "sql injection")
    add_title(slide, "SQL injection не проходит", "Burp Proxy фиксирует payload в POST /api/auth/login и ответ HTTP 401 Unauthorized; токен не выдан.")
    fit_picture(slide, SECURITY / "burp_sql_injection_http_history_cropped.png", 0.6, 2.1, 11.75, 2.9)
    fit_picture(slide, SECURITY / "sql_injection_check_evidence.png", 0.6, 5.15, 11.75, 1.55)
    add_footer(slide)

    slide = add_blank(prs)
    add_kicker(slide, "13", "db integrity")
    add_title(slide, "База данных сама держит границы целостности", "Даже при прямой ошибочной записи PostgreSQL отклоняет отрицательные платежи и осиротевшие связи.")
    fit_picture(slide, SECURITY / "security_db_constraints.png", 0.6, 2.05, 11.75, 2.25)
    fit_picture(slide, SECURITY / "security_rbac_403.png", 0.6, 4.55, 5.75, 1.85)
    fit_picture(slide, SECURITY / "security_audit_trail.png", 6.55, 4.55, 5.75, 1.85)
    add_footer(slide)

    slide = add_blank(prs)
    add_kicker(slide, "14", "defense notes")
    add_title(slide, "Что честно говорить на защите", "Это учебный стенд защищенной БД: показываем реализованные механизмы и не заявляем лишнюю промышленную инфраструктуру.")
    bullets = [
        "Реализовано: роли, JWT, bcrypt+salt, refresh hash, аудит, FK/CHECK/UNIQUE, параметризованный доступ к SQL.",
        "Проверено: SQLi login/search/DROP payload, RBAC 401/403, ограничения PostgreSQL, аудит изменений, HTML/JS payload как строка.",
        "Не заявляется как production: WAF, HTTPS-терминация, SIEM, secret manager, rate limiting и регламентные backup-job.",
        "Главная защита проекта: данные нельзя обойти через интерфейс, потому что правила закреплены на backend и в PostgreSQL.",
    ]
    y = 2.15
    for b in bullets:
        add_textbox(slide, 0.9, y, 10.9, 0.55, "• " + b, 18, False)
        y += 0.9
    add_footer(slide)

    prs.save(out)
    prs.save(src)
    print(out)
    print(src)


if __name__ == "__main__":
    main()
