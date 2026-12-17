import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def data_directory():
    # на хостинге используем постоянное хранилище
    configured = os.environ.get("APP_DATA_DIR")
    return Path(configured) if configured else PROJECT_ROOT / "data"


def database_path(app_directory=None):
    configured = os.environ.get("APP_DATA_DIR")
    directory = Path(configured) if configured else Path(app_directory or PROJECT_ROOT / "app")
    directory.mkdir(parents=True, exist_ok=True)
    return directory / "analysis.db"
