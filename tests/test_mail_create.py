"""mail_create / mail_forward_create: Validierung, Vorschau, Kommandos ohne SSH."""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402


@pytest.fixture
def fake_ssh(monkeypatch):
    calls = {"exec": [], "run": [], "script": []}
    state = {"exists": set()}

    def exec_(cmd, timeout=None):
        calls["exec"].append(cmd)
        if "domain --info example.ch" in cmd:
            return "info", "", 0
        if "domain --info" in cmd:
            return "", "Unable to find", 1
        if "mail --info" in cmd:
            addr = cmd.split()[-1].strip("'")
            return ("info", "", 0) if addr in state["exists"] else ("", "not found", 1)
        return "", "", 0

    def run(cmd, timeout=None):
        calls["run"].append(cmd)
        if "mail --create" in cmd:
            state["exists"].add(cmd.split("--create ")[1].split()[0].strip("'"))
        return "SUCCESS"

    def script(data):
        calls["script"].append(data)
        return "SUCCESS: Creation of mailname complete", "", 0

    monkeypatch.setattr(server, "_ssh_exec", exec_)
    monkeypatch.setattr(server, "ssh_run", run)
    monkeypatch.setattr(server, "_mail_run_script", script)
    return calls, state


def test_rejects_bad_address(fake_ssh):
    for bad in ["x", "a b@example.ch", "a@b@example.ch", "-x@example.ch", "x;rm@example.ch"]:
        with pytest.raises(ValueError):
            server.mail_create(bad)


def test_unknown_domain(fake_ssh):
    with pytest.raises(ValueError, match="nicht vorhanden"):
        server.mail_create("info@other.ch")


def test_existing_address(fake_ssh):
    _, state = fake_ssh
    state["exists"].add("info@example.ch")
    with pytest.raises(ValueError, match="existiert bereits"):
        server.mail_forward_create("info@example.ch", ["a@x.ch"])


def test_preview_does_nothing(fake_ssh):
    calls, _ = fake_ssh
    out = server.mail_create("kim@example.ch", password="Geheim-Passwort-123")
    assert out.startswith("Vorschau")
    assert "Geheim" not in out
    assert not calls["script"] and not calls["run"]


def test_password_only_on_stdin(fake_ssh):
    calls, _ = fake_ssh
    out = server.mail_create("kim@example.ch", password="Geheim-Passwort-123", confirm=True)
    assert "Geheim" not in out
    data = calls["script"][0]
    lines = data.split(b"\n")
    assert lines[1] == b"IFS= read -r PW"
    assert lines[2] == b"Geheim-Passwort-123"
    assert b"-mailbox true -passwd ''" in data
    assert all("Geheim" not in c for c in calls["run"] + calls["exec"])


def test_generated_password(fake_ssh):
    calls, _ = fake_ssh
    server.mail_create("kim@example.ch", confirm=True)
    data = calls["script"][0].decode()
    assert "/dev/urandom" in data and 'PSA_PASSWORD="$PW"' in data


def test_short_password(fake_ssh):
    with pytest.raises(ValueError, match="12-128"):
        server.mail_create("kim@example.ch", password="kurz")


def test_forward_command(fake_ssh):
    calls, _ = fake_ssh
    out = server.mail_forward_create(
        "vorstand@example.ch", ["a@example.ch", "B@Extern.ch", "a@example.ch"], confirm=True
    )
    cmd = calls["run"][0]
    assert "-mailbox false -forwarding true" in cmd
    assert "add:a@example.ch,b@extern.ch" in cmd
    assert "Kontrolle" in out


def test_forward_rejects_self_and_empty(fake_ssh):
    with pytest.raises(ValueError, match="sich selbst"):
        server.mail_forward_create("x@example.ch", ["x@example.ch"])
    with pytest.raises(ValueError, match="Mindestens"):
        server.mail_forward_create("x@example.ch", [])
    with pytest.raises(ValueError, match="Ungültige Zieladresse"):
        server.mail_forward_create("x@example.ch", ["a@x.ch,b@y.ch"])


def test_set_password_unknown(fake_ssh):
    with pytest.raises(ValueError, match="existiert in Plesk nicht"):
        server.mail_set_password("info@example.ch", "LangesPasswort12$", confirm=True)


def test_set_password_preview_and_run(fake_ssh):
    calls, state = fake_ssh
    state["exists"].add("info@example.ch")
    with pytest.raises(ValueError):
        server.mail_set_password("info@example.ch", "kurz")
    out = server.mail_set_password("info@example.ch", "LangesPasswort12$")
    assert "Vorschau" in out and "LangesPasswort12$" not in out
    assert not calls["script"]
    out = server.mail_set_password("info@example.ch", "LangesPasswort12$", confirm=True)
    data = calls["script"][-1]
    assert b"mail --update 'info@example.ch' -passwd ''" in data or b"mail --update info@example.ch -passwd ''" in data
    assert b"PSA_PASSWORD" in data
    assert "LangesPasswort12$" not in out
