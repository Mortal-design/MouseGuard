"""MouseGuard local paths and defaults."""
import os
from pathlib import Path

APP_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "MouseGuard"
LOG_PATH = APP_DIR / "events.csv"
DEFAULT_MODE = "observe"
