# RTC (TESDA Regional Training Center - Calabarzon)

Django-based workspace for the TESDA RTC Calabarzon dashboard, programs, special clients, compliance audit, and UTPRAS pages.

## Setup (Windows / PowerShell)

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
cd my_project
..\venv\Scripts\python.exe manage.py migrate
..\venv\Scripts\python.exe manage.py runserver
```

Open the app at `http://127.0.0.1:8000/`.

## Useful commands

Run from `my_project/`:

```powershell
..\venv\Scripts\python.exe manage.py check
..\venv\Scripts\python.exe manage.py test my_app
```

## Notes

- This project uses local SQLite (`my_project/db.sqlite3`) and local media uploads (`my_project/media/`) for development; both are ignored by git.
- The Django secret key in `settings.py` is a development default. Replace it and disable debug before any real deployment.
