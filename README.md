# ISPNet Control

ISPNet Control — курсовой full-stack проект по защищённой системе базы данных для интернет-провайдера. Проект показывает не одну таблицу с клиентами, а связанный рабочий контур: публичная заявка, CRM, договоры, биллинг, поддержка, NOC, портал абонента, аудит и отчёты.

В финальной сборке оставлены файлы, которые нужны для запуска, проверки и защиты. Локальные виртуальные окружения, кэши и временные render-папки в комплект для преподавателя класть не нужно.

## Что умеет проект

- Публичный сайт провайдера: главная, тарифы, зона покрытия, заявка на подключение.
- Внутренний кабинет: dashboard, CRM, заявки поддержки, биллинг, NOC, аудит, отчёты.
- Портал абонента: просмотр своих счетов и обращений.
- Backend API на FastAPI: JWT, refresh token, роли, Swagger.
- PostgreSQL БД: 17 схем, 48 таблиц, 67 индексов, 12 функций, 3 процедуры, 23 триггера, 30 представлений.
- Тестовые данные для защиты.
- Скрипты запуска и smoke-проверок.
- Финальные документы, РПЗ и презентация лежат в `report`.

## Стек

| Слой | Технологии |
| --- | --- |
| Frontend | Next.js 14, React 18, TypeScript, CSS/Tailwind-конфигурация |
| Backend | Python, FastAPI, SQLAlchemy, Pydantic, JWT |
| База данных | PostgreSQL 16, SQL-схемы, функции, процедуры, триггеры, views |
| Запуск | Docker Compose |
| Проверка | PowerShell/Bash smoke-скрипты, pytest, SQL validation |

## Структура архива

```text
backend/        FastAPI backend
frontend/       Next.js интерфейс
db/             SQL-схема, seed и validation
scripts/        запуск БД, smoke-проверки, full-check
docs/           свежие скриншоты интерфейса
report/         РПЗ, презентация, тестирование, матрица и подготовка к защите
```

## Быстрый запуск на Windows

Открой PowerShell в корне проекта.

```powershell
docker --version
docker compose version
```

Если команды работают, запускай проект:

```powershell
docker compose up -d --build
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\apply_db.ps1
```

Открой:

- frontend: `http://localhost:3000`
- запасной frontend-порт: `http://localhost:3001`
- backend health: `http://localhost:8000/api/health`
- Swagger: `http://localhost:8000/api/docs`

## Запуск на Linux/macOS/WSL

```bash
docker compose up -d --build
./scripts/apply_db.sh
```

Проверка API:

```bash
curl http://localhost:8000/api/health
```

## Учётные записи для проверки

| Роль | Логин | Пароль | Что показывать |
| --- | --- | --- | --- |
| Администратор | `admin@isp.local` | `admin` | центр, аудит, отчёты, безопасность |
| Оператор | `operator@isp.local` | `operator` | CRM, абоненты, заявки, биллинг |
| Инженер | `engineer@isp.local` | `engineer` | NOC, подключения |
| Абонент | `ivanov@isp.local` | `ivanov` | портал клиента |

## Полная проверка перед защитой

На Windows:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\full_check.ps1
```

В текущей проверке от 19.05.2026 эта команда завершилась `FULL CHECK OK`: Docker Compose поднял PostgreSQL/backend/frontend, SQL-слой применился, smoke API/routes/frontend прошли, backend pytest дал `5 passed`.

Отдельные проверки:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\smoke_api.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\smoke_routes.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\smoke_frontend.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\security_sql_injection_check.ps1
```

Backend-тесты вручную:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:PYTHONPATH="."
pytest -q tests
```

Frontend build вручную:

```powershell
cd frontend
npm.cmd install
npm.cmd run build
```

## Что показывать на защите

1. `http://localhost:3000` — публичный сайт.
2. `/tariffs` — тарифы.
3. `/connect` — отправить заявку.
4. `/login` — вход.
5. `/dashboard` — KPI и общая картина, лучше открыть под `admin`.
6. `/customers` — CRM, удобно открыть под `operator`.
7. `/tickets` — поддержка и SLA.
8. `/billing` — счета и платежи.
9. `/noc` — сетевые узлы и порты.
10. `/audit` — аудит действий.
11. `http://localhost:8000/api/docs` — Swagger.
12. `report/Матрица_соответствия_требованиям_ISPNet_Control.md` — закрытие требований.

## Типовые ошибки

### Docker не запущен

Симптом: `docker` не найден или compose не стартует.

Что делать: запусти Docker Desktop и повтори команду.

### Порт 3000 занят

Открой запасной адрес:

```text
http://localhost:3001
```

### БД пустая или нет демо-данных

Примени SQL-слой заново:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\apply_db.ps1
```

### Swagger не открывается

Проверь backend:

```powershell
docker compose logs backend --tail=100
```

### Логин не работает

Переинициализируй БД через `apply_db.ps1`: в скриптах есть слой `db/11_fix_passwords.sql`, который восстанавливает учебные пароли.

## Финальные документы

- `report/Пояснительная_записка_ISPNet_Control_ULTRA.docx`
- `report/Пояснительная_записка_ISPNet_Control_ULTRA.pdf`
- `report/Пояснительная_записка_ISPNet_Control_MAX.docx`
- `report/Пояснительная_записка_ISPNet_Control_MAX.pdf`
- `report/ISPNet_Control_MAX.pptx`
- `report/ISPNet_Control.pptx`
- `report/Матрица_соответствия_требованиям_ISPNet_Control.md`
- `report/Тестирование_проекта_ISPNet_Control.md`
- `report/Подготовка_к_защите_ISPNet_Control.md`
- `docs/screenshots_mono/01_public_home_desktop.png` ... `15_portal_desktop.png`
- `docs/report_visuals/` — схемы, графики и таблицы для расширенной РПЗ.
- `docs/security/sql_injection_check_output.txt` и `docs/security/sql_injection_check_evidence.png`
- `docs/security/burp_sql_injection_http_history_cropped.png` — скрин Burp Suite с payload и ответом `HTTP 401`.
- `docs/security/burp_repeater_sql_injection_login.http` — запрос для Burp Repeater.

## Фактическая проверка текущей сборки

19.05.2026 проект был проверен на этой машине через `scripts/full_check.ps1`. Реально выполнены Docker Compose build/up, применение SQL-скриптов, API smoke, route/RBAC smoke, frontend route smoke, backend compileall и backend pytest через Docker-образ. Итог: `FULL CHECK OK`, `5 passed`, без фатальных ошибок в свежих логах backend/frontend. Отдельно выполнен `scripts/security_sql_injection_check.ps1`: обход логина через `' OR '1'='1` не прошёл, payload с `DROP TABLE` сохранился как данные и не удалил таблицу `crm.customer`.


## MAX-обновление визуала и защиты

В этой сборке дополнительно подготовлен чёрно-белый визуальный слой для защиты:

- монохромные изображения интерфейса: `docs/screenshots_mono/`;
- свежие кадры публичных, мобильных и внутренних экранов: `docs/screenshots_mono/01_public_home_desktop.png` ... `15_portal_desktop.png`;
- расширенная печатная РПЗ с графиками, схемами, таблицами БД/API и фрагментами исходного кода: `report/Пояснительная_записка_ISPNet_Control_ULTRA.docx`;
- подготовленная HSE-style презентация: `report/ISPNet_Control_MAX.pptx`.

В исходном frontend оставлены оригинальные изображения, но рабочие страницы переведены на `*-mono.jpg` и спокойную ЧБ-палитру через финальный слой в `frontend/app/globals.css`.
