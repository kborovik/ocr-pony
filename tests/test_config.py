"""Settings-central tests (V12, V10)."""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from ocr_pony import config
from ocr_pony.config import (
    DEFAULT_LOG_DIR,
    DEFAULT_MODEL,
    ENV_LOG_DIR,
    ENV_LOGFIRE_TOKEN,
    ENV_SEND_TO_LOGFIRE,
    ENV_XAI_API_KEY,
    SETTINGS_ENV_KEYS,
    require_api_key,
    resolve_log_dir,
)
from ocr_pony.errors import ConfigError

_REPO_ROOT = Path(__file__).resolve().parents[1]
_SRC = _REPO_ROOT / "src" / "ocr_pony"
_ENV_EXAMPLE = _REPO_ROOT / ".env.example"

# Modules that must not redefine settings constants or hardcode env key strings.
_CONSUMER_MODULES = (
    _SRC / "extract.py",
    _SRC / "obs.py",
    _SRC / "cli.py",
    _SRC / "document.py",
    _SRC / "schema.py",
    _SRC / "errors.py",
)

_FORBIDDEN_ASSIGN_NAMES = frozenset(
    {
        "DEFAULT_MODEL",
        "DEFAULT_LOG_DIR",
        "ENV_XAI_API_KEY",
        "ENV_LOG_DIR",
        "ENV_SEND_TO_LOGFIRE",
        "ENV_LOGFIRE_TOKEN",
    }
)

_ENV_KEY_LITERALS = frozenset(
    {
        "XAI_API_KEY",
        "OCR_PONY_LOG_DIR",
        "LOGFIRE_SEND_TO_LOGFIRE",
        "LOGFIRE_TOKEN",
    }
)


def test_default_model_is_grok() -> None:
    assert DEFAULT_MODEL == "xai:grok-4.5"


def test_default_log_dir() -> None:
    assert DEFAULT_LOG_DIR == ".logs"


def test_resolve_log_dir_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(ENV_LOG_DIR, raising=False)
    assert resolve_log_dir() == Path(DEFAULT_LOG_DIR)


def test_resolve_log_dir_env_override(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    target = tmp_path / "custom-logs"
    monkeypatch.setenv(ENV_LOG_DIR, str(target))
    assert resolve_log_dir() == target


def test_resolve_log_dir_blank_env_uses_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(ENV_LOG_DIR, "   ")
    assert resolve_log_dir() == Path(DEFAULT_LOG_DIR)


def test_require_api_key_returns_value(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(ENV_XAI_API_KEY, "sk-test")
    assert require_api_key() == "sk-test"


def test_require_api_key_missing_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(ENV_XAI_API_KEY, raising=False)
    with pytest.raises(ConfigError, match=ENV_XAI_API_KEY):
        require_api_key()


def test_require_api_key_blank_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(ENV_XAI_API_KEY, "  ")
    with pytest.raises(ConfigError, match=ENV_XAI_API_KEY):
        require_api_key()


def test_settings_env_keys_complete() -> None:
    """SETTINGS_ENV_KEYS lists every documented settings key (I.env)."""
    assert ENV_XAI_API_KEY in SETTINGS_ENV_KEYS
    assert ENV_LOG_DIR in SETTINGS_ENV_KEYS
    assert ENV_SEND_TO_LOGFIRE in SETTINGS_ENV_KEYS
    assert ENV_LOGFIRE_TOKEN in SETTINGS_ENV_KEYS
    assert set(SETTINGS_ENV_KEYS) == {
        ENV_XAI_API_KEY,
        ENV_LOG_DIR,
        ENV_SEND_TO_LOGFIRE,
        ENV_LOGFIRE_TOKEN,
    }


def test_env_example_exists() -> None:
    assert _ENV_EXAMPLE.is_file()


def test_env_example_covers_all_settings_keys() -> None:
    """V12 / I.files: .env.example documents every key owned by config."""
    text = _ENV_EXAMPLE.read_text(encoding="utf-8")
    for key in SETTINGS_ENV_KEYS:
        assert key in text, f".env.example missing documented key {key!r}"


def test_consumers_do_not_redefine_settings_constants() -> None:
    """V12: settings constants assigned only in ocr_pony.config."""
    for path in _CONSUMER_MODULES:
        if not path.is_file():
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id in _FORBIDDEN_ASSIGN_NAMES:
                        pytest.fail(f"{path.name} redefines settings constant {target.id!r}")
            if (
                isinstance(node, ast.AnnAssign)
                and isinstance(node.target, ast.Name)
                and node.target.id in _FORBIDDEN_ASSIGN_NAMES
            ):
                pytest.fail(f"{path.name} redefines settings constant {node.target.id!r}")


def test_consumers_do_not_hardcode_env_key_literals() -> None:
    """V12: env-key string literals only in config (and tests/docs)."""
    for path in _CONSUMER_MODULES:
        if not path.is_file():
            continue
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and node.value in _ENV_KEY_LITERALS
            ):
                pytest.fail(f"{path.name} hardcodes env key literal {node.value!r}")


def test_extract_imports_default_model_from_config() -> None:
    """Consumers use config.DEFAULT_MODEL (import graph check)."""
    extract_src = (_SRC / "extract.py").read_text(encoding="utf-8")
    assert re.search(
        r"from ocr_pony\.config import[\s\S]*?DEFAULT_MODEL",
        extract_src,
    )
    assert "DEFAULT_MODEL" not in extract_src.split("from ocr_pony.config")[0]


def test_obs_imports_resolve_log_dir_from_config() -> None:
    obs_src = (_SRC / "obs.py").read_text(encoding="utf-8")
    assert "from ocr_pony.config import" in obs_src
    assert "resolve_log_dir" in obs_src
    # no local def of resolve_log_dir
    tree = ast.parse(obs_src)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "resolve_log_dir":
            pytest.fail("obs.py still defines resolve_log_dir locally")


def test_config_module_is_sole_os_environ_key_owner() -> None:
    """config owns ENV_* string values; they match literal table."""
    assert config.ENV_XAI_API_KEY == "XAI_API_KEY"
    assert config.ENV_LOG_DIR == "OCR_PONY_LOG_DIR"
    assert config.ENV_SEND_TO_LOGFIRE == "LOGFIRE_SEND_TO_LOGFIRE"
    assert config.ENV_LOGFIRE_TOKEN == "LOGFIRE_TOKEN"
