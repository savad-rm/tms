# Tender Management System

Greenfield enterprise Tender Management System (TMS) for medical-equipment and pharmaceutical trading operations.

## Status

The approved baseline is Django 5.2 LTS, Django REST Framework, PostgreSQL, Redis/Celery, and a React/TypeScript web client. The BRD and legacy generated handbook are retained under `docs/source`; concise, implementation-facing documents live under `docs/`.

## Documentation

Start with [`docs/INDEX.md`](docs/INDEX.md). Product changes must update the SRS and traceability matrix before or with implementation.

## Delivery sequence

1. Platform, identity, RBAC, audit, and administration.
2. Customer/product/supplier masters and tender intake.
3. RFQ and quotation comparison.
4. Commercial/technical proposals, documents, and approvals.
5. Samples, labels, submission, outcome, fulfillment, closure, and reporting.

## Local development

Prerequisites are Python 3.12+ (production target 3.13), Node.js 24+, PostgreSQL/Redis through Docker, or SQLite for quick backend-only development.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".\backend[dev]"
cd backend
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py seed_demo
..\.venv\Scripts\python.exe manage.py runserver
```

In another terminal:

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Open `http://127.0.0.1:5173`. The development-only seed account is `admin@tms.local` / `ChangeMe123!`; change or remove it for any shared environment. For the full container stack, copy `.env.example` to `.env`, replace its secrets, and run `docker compose up --build`.

## Quality commands

```powershell
cd backend
..\.venv\Scripts\ruff.exe check .
..\.venv\Scripts\pytest.exe
..\.venv\Scripts\python.exe manage.py spectacular --file openapi.yaml --validate
cd ..\frontend
npm.cmd run lint
npm.cmd run build
```
