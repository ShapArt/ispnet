.PHONY: up db down api web zip test static docs

up:
	docker compose up -d --build

db:
	./scripts/apply_db.sh

down:
	docker compose down

api:
	cd backend && uvicorn app.main:app --reload --port 8000

web:
	cd frontend && npm install && npm run dev

test:
	python backend/tests/test_security_contracts.py

static:
	find backend/app -name '*.py' -print0 | xargs -0 python -m py_compile

docs:
	@echo "RPZ: docs/RPZ_ISPNet_Adult_2026.docx"
	@echo "Figures: docs/figures/"

zip:
	./scripts/build_zip.sh ispnet-adult.zip


validate-db:
	./scripts/apply_db.sh

backend-static:
	python -m compileall backend/app backend/tests

frontend-build:
	cd frontend && npm run build

senior-checklist:
	@echo "1. docker compose up -d --build"
	@echo "2. ./scripts/apply_db.sh"
	@echo "3. backend pytest + frontend build"
	@echo "4. login as admin/operator/engineer/ivanov"
	@echo "5. screenshots into docs/screenshots"


principal-validate:
	./scripts/apply_db.sh

principal-docs:
	@echo "Principal RPZ: docs/RPZ_ISPNet_Principal_2026.docx"
	@echo "Principal docs: ENTERPRISE_BLUEPRINT, SECURITY_CONTROL_TRACEABILITY, PRINCIPAL_TEST_MATRIX"

smoke-flow:
	@echo "1) login admin@isp.local/admin"
	@echo "2) dashboard -> security -> ops -> provisioning -> reports -> portal"
	@echo "3) run SQL: db/10_principal_validation.sql"

final-smoke:
	./scripts/smoke_api.sh

load-test:
	cd tests/load && locust -f locustfile.py --host=http://localhost:8000

final-checklist:
	@echo "1. docker compose up -d --build"
	@echo "2. ./scripts/apply_db.sh"
	@echo "3. ./scripts/smoke_api.sh"
	@echo "4. cd frontend && npm install && npm run build"
	@echo "5. locust -f tests/load/locustfile.py --host=http://localhost:8000"
