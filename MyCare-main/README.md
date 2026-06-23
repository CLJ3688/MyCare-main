# MyCare

MyCare is a Flask and SQLite web application for Long-Term Care 3.0 policy
guidance. It provides account management, grounded chat answers with official
citations, browser speech input, conversation history, and an administrator
dashboard.

## Requirements

- Python 3.13
- Windows PowerShell commands below, or equivalent commands for your platform

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe run.py
```

Open http://127.0.0.1:5000. On first development startup, MyCare creates
`instance/mycare.db` and loads the official starter knowledge.

## Create an administrator

```powershell
.\.venv\Scripts\flask.exe --app run.py create-admin admin@example.com
```

The command prompts for a password without echoing it.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing
.\.venv\Scripts\python.exe -m compileall app tests
```

## Current AI behavior

The first version uses a local, deterministic, source-grounded answer adapter.
It never sends conversation or contact data to an external model. A cloud LLM
can be added later behind the existing service boundary after the provider and
data-processing policy are approved.

## Official implementation references

- Flask application factories:
  https://flask.palletsprojects.com/en/stable/patterns/appfactories/
- Flask blueprints:
  https://flask.palletsprojects.com/en/stable/blueprints/
- Flask testing with pytest:
  https://flask.palletsprojects.com/en/stable/testing/
- Flask-SQLAlchemy quick start:
  https://flask-sqlalchemy.palletsprojects.com/en/stable/quickstart/
- Flask-WTF CSRF protection:
  https://flask-wtf.readthedocs.io/en/latest/csrf/
- Vue application API:
  https://vuejs.org/api/application.html
- Bootstrap accessibility:
  https://getbootstrap.com/docs/5.3/getting-started/accessibility/
- Web Speech API:
  https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API/Using_the_Web_Speech_API

