from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Dict
import json


BASE_DIR = Path(__file__).resolve().parents[1]
CONFIG_DIR = BASE_DIR / "config"


@lru_cache(maxsize=1)
def load_registry_config() -> Dict[str, Any]:
    with open(CONFIG_DIR / "capabilities.json", "r", encoding="utf-8") as fh:
        return json.load(fh)
