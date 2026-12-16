"""mail_service_set: Status lesen, Vorschau, Kommando ohne SSH."""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402


@pytest.fixture
def fake(monkeypatch):
    state = {"mail": "On", "runs": []}

    def exec_(cmd, timeout=None):
        if "domain --info example.ch" in cmd:
            return f"Domain name: example.ch\nMail service: {state['mail']}\n", "", 0
        return "", "not found", 1

    def run(cmd, timeout=None):
        state["runs"].append(cmd)
        if "-mail_service false" in cmd:
            state["mail"] = "Off"
        return "SUCCESS"

    monkeypatch.setattr(server, "_ssh_exec", exec_)
    monkeypatch.setattr(server, "ssh_run", run)
    return state


def test_preview_and_disable(fake):
    assert "on -> off" in server.mail_service_set("example.ch", False)
    assert not fake["runs"]
    out = server.mail_service_set("example.ch", False, confirm=True)
    assert "jetzt off" in out and "-mail_service false" in fake["runs"][-1]
    assert "bereits off" in server.mail_service_set("example.ch", False, confirm=True)


def test_unknown_domain(fake):
    with pytest.raises(ValueError):
        server.mail_service_set("other.ch", False)


@pytest.mark.parametrize("raw,expected", [
    ("On", "on"), ("Enabled", "on"), ("Off", "off"),
    ("Disabled", "off"), ("Not configured", "off"),
])
def test_state_values(fake, raw, expected):
    fake["mail"] = raw
    assert server._mail_service_state("example.ch") == expected


def test_disable_with_enabled_and_not_configured(fake, monkeypatch):
    """Plesk 18.0.8x: "Enabled" vorher, "Not configured" nachher."""
    fake["mail"] = "Enabled"

    def run(cmd, timeout=None):
        fake["runs"].append(cmd)
        fake["mail"] = "Not configured"
        return "SUCCESS"

    monkeypatch.setattr(server, "ssh_run", run)
    out = server.mail_service_set("example.ch", False, confirm=True)
    assert "vorher on, jetzt off" in out and "WARNUNG" not in out
