from __future__ import annotations

from pathlib import Path

from pptx import Presentation


ROOT = Path(__file__).resolve().parents[1]
PPTX = ROOT / "report" / "ISPNet_Control_MAX.pptx"
PPTX_COPY = ROOT / "report" / "ISPNet_Control.pptx"
BURP_WIDE = ROOT / "docs" / "security" / "burp_sql_injection_slide_wide.png"


REPLACEMENTS = {
    "Публичная часть не объясняет проект — она продаёт подключение": "Публичная часть показывает понятный сценарий подключения",
    "CRM, счета, NOC и аудит находятся в одном стиле и не выглядят как разные учебные заготовки.": "CRM, счета, NOC и аудит находятся в одном стиле и выглядят как единая рабочая система.",
    "Безопасность закрыта ролями, сессиями и аудитом": "Безопасность закрыта ролями, параметрами SQL и аудитом",
    "Смысл слайда — показать не “галочку”, а границы доступа и фиксирование действий.": "Смысл слайда — показать проверяемые механизмы: RBAC, bind-параметры, аудит и SQLi-check.",
    "границы доступа": "SQL injection",
    "запуск и демо‑доступы": "запуск и учётные данные",
    "запуск и демо-доступы": "запуск и учётные данные",
    "Говорить коротко: “доступ разделён по ролям; критичные операции пишутся в аудит; SQL‑проверки подтверждают целостность”.": "Говорить коротко: “SQL injection не проходит; ввод идёт через bind-параметры; роли и аудит ограничивают действия”.",
    "Burp: Burp: HTTP 401": "Burp: HTTP 401",
}


def iter_shapes(shapes):
    for shape in shapes:
        yield shape
        if hasattr(shape, "shapes"):
            yield from iter_shapes(shape.shapes)


def main() -> None:
    prs = Presentation(PPTX)
    replacements = 0

    for slide in prs.slides:
        for shape in iter_shapes(slide.shapes):
            if not getattr(shape, "has_text_frame", False) or not shape.text:
                continue

            old_text = shape.text
            new_text = old_text
            for old, new in REPLACEMENTS.items():
                new_text = new_text.replace(old, new)

            if new_text != old_text:
                shape.text = new_text
                replacements += 1

    if BURP_WIDE.exists() and len(prs.slides) >= 9:
        security_slide = prs.slides[8]
        pictures = [shape for shape in security_slide.shapes if shape.shape_type == 13]
        if len(pictures) >= 2:
            target = pictures[1]
            left, top, width, height = target.left, target.top, target.width, target.height
            target._element.getparent().remove(target._element)
            security_slide.shapes.add_picture(str(BURP_WIDE), left, top, width=width, height=height)

    prs.save(PPTX)
    PPTX_COPY.write_bytes(PPTX.read_bytes())
    print(f"Updated {replacements} text boxes in {PPTX}")


if __name__ == "__main__":
    main()
