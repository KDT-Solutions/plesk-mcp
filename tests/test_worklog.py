"""Protokoll für die Leistungserfassung: was gemeldet wird und was nie."""

import http.server
import json
import threading

import pytest

import worklog


@pytest.fixture
def sink(monkeypatch, tmp_path):
    got, fail = [], [0]

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            code = 200
            if fail[0]:
                fail[0] -= 1
                code = 503
            else:
                got.append((self.headers["Authorization"], body))
            self.send_response(code)
            self.end_headers()
            self.wfile.write(b"{}")

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    (tmp_path / "work.token").write_text("t" * 64)
    monkeypatch.setenv("WORKLOG_URL", f"http://127.0.0.1:{srv.server_port}")
    monkeypatch.setenv("WORKLOG_TOKEN_FILE", str(tmp_path / "work.token"))
    monkeypatch.setattr(worklog.time, "sleep", lambda s: None)
    yield got, fail
    srv.shutdown()


def test_reports_only_whitelisted_fields(sink):
    got, fail = sink
    fail[0] = 2  # Ausfall: wird nachgeliefert
    args = {"agent": "PC-1", "command": "net user x geheim", "password": "geheim", "content": "Text", "action": "restart", "confirm": True}
    worklog.record("run_command", args, kind="write", result={"hostname": "PC-1", "client": "Muster", "site": "Büro", "result": "geheim"})
    worklog._queue.join()
    auth, body = got[0]
    item = body["items"][0]
    assert auth == "Bearer " + "t" * 64 and body["event"] == "activity"
    assert item["targets"] == ["PC-1", "Muster/Büro", "Muster"] and item["detail"] == "restart" and item["ref"]
    assert "geheim" not in json.dumps(body) and "Text" not in json.dumps(body)


def test_disabled_without_url(monkeypatch):
    monkeypatch.delenv("WORKLOG_URL", raising=False)
    worklog.record("x", {}, kind="write")
    assert worklog._queue.empty()


def test_kinds(monkeypatch):
    monkeypatch.setattr(worklog, "_writes", None)
    k = worklog.kind_of
    assert k("list_x", {}, None, False) == "read" and k("anything", {}, True, True) == "read"
    assert k("dns_add", {}, None, True) == "preview" and k("dns_add", {"confirm": False}, None, True) == "preview"
    assert k("dns_add", {"confirm": True}, None, True) == "write" and k("execute_plan", {"confirmed": True}, None, True) == "write"
    assert k("run", {"confirm": True}, None, True, {"preview": True}) == "preview" and k("prepare_change", {}, None, False) == "preview"
    assert k("replace_text", {}, False, False) == "write"
    monkeypatch.setattr(worklog, "_writes", frozenset({"send"}))
    assert k("storage", {}, None, False) == "read" and k("send", {}, None, False) == "write"
