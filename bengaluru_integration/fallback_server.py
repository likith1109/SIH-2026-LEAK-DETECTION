"""Serve a runnable copy of the unchanged original dashboard on its own port."""
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from .fallback.dashboard.backend.main import app
frontend=Path(__file__).resolve().parent/'fallback/dashboard/frontend/dist'
if frontend.exists():
    app.mount('/',StaticFiles(directory=frontend,html=True),name='preserved_dashboard')
