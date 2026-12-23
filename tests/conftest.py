import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as app_module


@pytest.fixture
def clock(monkeypatch):
    class Clock:
        now = 1_000_000.0

        def time(self):
            return self.now

    fake = Clock()
    monkeypatch.setattr(app_module, "time", fake)
    return fake


@pytest.fixture
def client(tmp_path, monkeypatch, clock):
    demo = tmp_path / "demo"
    demo.mkdir()
    (demo / "demo.txt").write_text("8.8.4.0/24\n1.1.1.0/24\n10.0.0.0/8\n")
    (demo / "demo.v6.txt").write_text("2606:4700::/32\nfc00::/7\n")
    monkeypatch.setattr(app_module, "SERVICES_DIR", str(tmp_path))
    monkeypatch.setattr(app_module, "_generate_history", {})
    return TestClient(app_module.app)
