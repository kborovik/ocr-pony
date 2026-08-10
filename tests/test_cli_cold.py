"""Cold-path heavy-dep tests (V4, V10).

``--help`` / ``--version`` / bare invoke must leave ``pydantic_ai`` and
``logfire`` unloaded. Run probes in a fresh subprocess so suite imports
cannot pollute ``sys.modules``.
"""

from __future__ import annotations

import subprocess
import sys
from textwrap import dedent

_HEAVY = ("pydantic_ai", "logfire")

_PROBE = dedent(
    """\
    import sys
    from click.testing import CliRunner
    from ocr_pony.cli import main

    runner = CliRunner()
    result = runner.invoke(main, {args!r})
    assert result.exit_code == 0, (result.exit_code, result.output, result.exception)

    def _loaded(name: str) -> bool:
        return name in sys.modules or any(
            k == name or k.startswith(name + ".") for k in sys.modules
        )

    loaded = [n for n in {heavy!r} if _loaded(n)]
    assert not loaded, f"heavy deps loaded on cold path: {{loaded}}"
    print("OK")
    """
)


def _run_cold(args: list[str]) -> subprocess.CompletedProcess[str]:
    script = _PROBE.format(args=args, heavy=_HEAVY)
    return subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        check=False,
    )


def test_help_leaves_heavy_deps_unloaded() -> None:
    """V4: --help must not import pydantic_ai or logfire."""
    proc = _run_cold(["--help"])
    assert proc.returncode == 0, proc.stdout + "\n" + proc.stderr
    assert "OK" in proc.stdout


def test_version_leaves_heavy_deps_unloaded() -> None:
    """V4: --version must not import pydantic_ai or logfire."""
    proc = _run_cold(["--version"])
    assert proc.returncode == 0, proc.stdout + "\n" + proc.stderr
    assert "OK" in proc.stdout


def test_bare_leaves_heavy_deps_unloaded() -> None:
    """V4: bare invoke (help exit 0) must not import pydantic_ai or logfire."""
    proc = _run_cold([])
    assert proc.returncode == 0, proc.stdout + "\n" + proc.stderr
    assert "OK" in proc.stdout
