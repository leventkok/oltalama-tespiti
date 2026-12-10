# Demo API

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r apps\api\requirements.txt
uvicorn app.main:app --app-dir apps/api --reload --port 8000
```

Swagger: http://localhost:8000/docs
