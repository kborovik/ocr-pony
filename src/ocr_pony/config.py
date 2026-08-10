"""Central settings surface (V12).

Env names, defaults, and ``DEFAULT_MODEL`` live only here.
Consumers import; no scattered ``os.environ`` key strings outside this module.
"""

from __future__ import annotations

import os
from pathlib import Path

from ocr_pony.errors import ConfigError

# Environment variable names (I.env)
ENV_XAI_API_KEY: str = "XAI_API_KEY"
ENV_LOG_DIR: str = "OCR_PONY_LOG_DIR"
ENV_SEND_TO_LOGFIRE: str = "LOGFIRE_SEND_TO_LOGFIRE"
ENV_LOGFIRE_TOKEN: str = "LOGFIRE_TOKEN"

# Defaults
DEFAULT_LOG_DIR: str = ".logs"
DEFAULT_MODEL: str = "xai:grok-4.5"
# Seconds between "still waiting" progress lines during the model call (V7 wait-gap).
DEFAULT_MODEL_HEARTBEAT_S: float = 10.0

# Documented keys for .env.example coverage checks (V12, I.files)
SETTINGS_ENV_KEYS: tuple[str, ...] = (
    ENV_XAI_API_KEY,
    ENV_LOG_DIR,
    ENV_SEND_TO_LOGFIRE,
    ENV_LOGFIRE_TOKEN,
)


def resolve_log_dir() -> Path:
    """Return the local log/span directory from env or default."""
    raw = os.environ.get(ENV_LOG_DIR)
    if raw is None or raw.strip() == "":
        return Path(DEFAULT_LOG_DIR)
    return Path(raw)


def require_api_key() -> str:
    """Return XAI_API_KEY or raise ConfigError."""
    key = os.environ.get(ENV_XAI_API_KEY)
    if key is None or key.strip() == "":
        raise ConfigError(f"{ENV_XAI_API_KEY} is not set; export it to call xAI Grok")
    return key
