import os
import tempfile
from pathlib import Path

# Aislar los tests en un data dir temporal ANTES de importar la app
_tmp = tempfile.mkdtemp(prefix="riffmaster-test-")
os.environ["RIFFMASTER_DATA_DIR"] = _tmp

from riffmaster import config  # noqa: E402

config.DATA_DIR = Path(_tmp)
config.SONGS_DIR = config.DATA_DIR / "songs"
config.DB_PATH = config.DATA_DIR / "riffmaster.db"
