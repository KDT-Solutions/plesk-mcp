"""hosting_set_forwarding: Vorschau, Kommando, Schutz vor Webhosting (ohne SSH)."""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402


@pytest.fixture
def fake(monkeypatch):
    state = {"htype": "none", "target": "", "runs": []}

    def exec_(cmd, timeout=None):
        if "plesk db" in cmd and "example.ch" in cmd:
            return f"{state['htype']}\t{state['target']}\n", "", 0
        if "plesk db" in cmd:
            return "", "", 0
        if "ipmanage -l" in cmd:
            return "State Type IP Clients Hosting PublicIP\n0 S eth0:192.0.2.10/24 5 5 -\n", "", 0
        return "", "not found", 1

    def run(cmd, timeout=None):
        state["runs"].append(cmd)
        state["htype"] = "frm_fwd" if "-hst_type frm" in cmd else "std_fwd"
        state["target"] = cmd.rsplit("-target_url ", 1)[1].strip("'")
        return "SUCCESS"

    monkeypatch.setattr(server, "_ssh_exec", exec_)
    monkeypatch.setattr(server, "ssh_run", run)
    return state


def test_preview_and_set(fake):
    out = server.hosting_set_forwarding("example.ch", "https://example.com")
    assert "kein Hosting -> Weiterleitung (301) -> https://example.com (IP 192.0.2.10)" in out
    assert not fake["runs"]
    out = server.hosting_set_forwarding("example.ch", "https://example.com", confirm=True)
    assert "-hosting true -ip 192.0.2.10 -hst_type std -target_url https://example.com" in fake["runs"][-1]
    assert "jetzt Weiterleitung (301) -> https://example.com" in out
    assert "WARNUNG" not in out
    assert "nichts geändert" in server.hosting_set_forwarding("example.ch", "https://example.com", confirm=True)


def test_change_target_without_hosting_flag(fake):
    fake["htype"], fake["target"] = "std_fwd", "https://old.example.com"
    server.hosting_set_forwarding("example.ch", "https://example.com", confirm=True)
    assert "-hosting true" not in fake["runs"][-1]


def test_refuses_webhosting(fake):
    fake["htype"] = "vrt_hst"
    with pytest.raises(ValueError, match="Webhosting"):
        server.hosting_set_forwarding("example.ch", "https://example.com", confirm=True)
    assert not fake["runs"]


@pytest.mark.parametrize("url", ["ftp://example.com", "https://example.com/'; rm", "example.com", "https://"])
def test_invalid_url(fake, url):
    with pytest.raises(ValueError):
        server.hosting_set_forwarding("example.ch", url)


def test_unknown_domain(fake):
    with pytest.raises(ValueError):
        server.hosting_set_forwarding("other.ch", "https://example.com")


def test_foreign_ip_refused(fake):
    with pytest.raises(ValueError, match="Shared-IP"):
        server.hosting_set_forwarding("example.ch", "https://example.com", ip="198.51.100.1", confirm=True)
    assert not fake["runs"]


def test_trailing_slash_no_warning(fake, monkeypatch):
    orig = server.ssh_run

    def run(cmd, timeout=None):
        out = orig(cmd, timeout)
        fake["target"] += "/"
        return out

    monkeypatch.setattr(server, "ssh_run", run)
    out = server.hosting_set_forwarding("example.ch", "https://example.com", confirm=True)
    assert "WARNUNG" not in out
    assert "nichts geändert" in server.hosting_set_forwarding("example.ch", "https://example.com", confirm=True)
