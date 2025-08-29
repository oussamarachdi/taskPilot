from pathlib import Path
import os


ROOT = Path(__file__).parent
DB_PATH = ROOT / "taskpilot.db"
PORT = int(os.environ.get("TASKPILOT_PORT", 8000))