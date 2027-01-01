# SculptForge - ComfyUI node tests: shared fixtures.
# SPDX-License-Identifier: GPL-3.0-or-later
import json
import os
import stat
import sys

import pytest

PACK_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PACK_DIR)

from sculptforge_comfy import cli, paths  # noqa: E402


@pytest.fixture(autouse=True)
def comfy_dirs(tmp_path, monkeypatch):
    """Point the input/output/temp folders at a fresh directory for every test."""
    def fallback(name):
        path = tmp_path / "comfy" / name
        path.mkdir(parents=True, exist_ok=True)
        return str(path)

    monkeypatch.setattr(paths, "folder_paths", None)
    monkeypatch.setattr(paths, "_fallback", fallback)
    return tmp_path / "comfy"


def _make_exe(exe, source):
    """A real .exe that runs the Python source: the launcher pip puts in front of its scripts."""
    from distlib.scripts import ScriptMaker
    scripts = exe.parent.parent / "scripts"
    scripts.mkdir()
    (scripts / (exe.stem + ".py")).write_text("#!python\n" + source, encoding="utf-8")
    ScriptMaker(str(scripts), str(exe.parent)).make(exe.stem + ".py")
    assert exe.is_file()


@pytest.fixture
def fake_cli(tmp_path, monkeypatch):
    """Install tests/fake_cli.py as $SCULPTFORGE_CLI; returns a helper to read its call log."""
    exe = tmp_path / "bin" / ("sculptforge-cli" + cli._EXE)
    exe.parent.mkdir()
    with open(os.path.join(os.path.dirname(__file__), "fake_cli.py"), encoding="utf-8") as f:
        source = f.read()
    if sys.platform == "win32":
        _make_exe(exe, source)
    else:
        exe.write_text(f"#!{sys.executable}\n" + source)
        exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
    log = tmp_path / "calls.jsonl"
    monkeypatch.setenv(cli.CLI_ENV, str(exe))
    monkeypatch.setenv("FAKE_SF_LOG", str(log))

    class Calls:
        path = str(exe)

        def __call__(self):
            if not log.exists():
                return []
            return [json.loads(l) for l in log.read_text(encoding="utf-8").splitlines()]

    return Calls()
