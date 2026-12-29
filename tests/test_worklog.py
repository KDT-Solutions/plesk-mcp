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


def test_ticket_and_purpose(sink):
    import asyncio

    got, _ = sink

    class Tool:
        def __init__(self, name, props):
            self.name, self.annotations, self.parameters = name, None, {"properties": props}

    class Manager:
        tools = [Tool("run_command", {"confirm": {}}), Tool("list_things", {})]
        seen = None

        def list_tools(self):
            return self.tools

        def get_tool(self, name):
            return next((t for t in self.tools if t.name == name), None)

        async def call_tool(self, name, arguments):
            self.seen = arguments
            return {"hostname": "PC-1"}

    class Mcp:
        _tool_manager = Manager()

    before = worklog._source, worklog._area, worklog._writes
    try:
        worklog.install(Mcp, "test-mcp")
        tools = {t.name: t.parameters["properties"] for t in Mcp._tool_manager.list_tools()}
        assert set(worklog.EXTRA) <= set(tools["run_command"]) and not set(worklog.EXTRA) & set(tools["list_things"])
        asyncio.run(Mcp._tool_manager.call_tool("run_command", {"agent": "x", "confirm": True, "work_ticket": "Ticket#4711", "work_purpose": "Drucker  eingerichtet"}))
        worklog._queue.join()
    finally:
        worklog._source, worklog._area, worklog._writes = before
    assert Mcp._tool_manager.seen == {"agent": "x", "confirm": True}  # das Tool sieht die Felder nicht
    item = got[-1][1]["items"][0]
    assert item["ticket"] == "4711" and item["purpose"] == "Drucker eingerichtet"
