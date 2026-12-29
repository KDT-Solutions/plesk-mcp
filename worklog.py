"""Protokoll aller Tool-Aufrufe an eine Leistungserfassung (locationTime, POST /work).

Die Datei wird in mehreren MCP-Servern gleich verwendet. Jeder Aufruf wird mit Zeitpunkt, Tool, Ziel
(Domain, Gerät, Tenant, Ordner) und Ergebnis gemeldet: gelesen, Vorschau oder ausgeführt.
Übertragen werden nur die Felder aus TARGET_KEYS, DETAIL_KEYS und EXTRA, nie Befehle, Passwörter,
Inhalte oder Ergebnisse. Ausführende Tools erhalten dafür zwei freiwillige Felder (EXTRA): Ticketnummer
und Zweck. Sie werden vor der Ausführung entfernt, das Tool selbst sieht sie nicht. Ein Ausfall der Gegenstelle blockiert kein Tool: Meldungen bleiben in
der Warteschlange und werden erneut versucht.

Umgebung: WORKLOG_URL (leer = aus), WORKLOG_TOKEN_FILE.
"""

from __future__ import annotations

import datetime
import functools
import json
import logging
import os
import queue
import re
import threading
import time
import urllib.error
import urllib.request
import uuid
from typing import Any

logger = logging.getLogger("worklog")

TARGET_KEYS = ("agent", "hostname", "domain", "site", "console", "tenant", "customer", "path")
DETAIL_KEYS = ("message", "title", "plugin", "slug", "theme", "post_id", "action", "kind", "type", "subdomain", "username", "path", "ticket_id")
EXTRA = {
    "work_ticket": {"type": "string", "description": "Ticketnummer (nicht die interne ID), zu der diese Arbeit gehört. Bei Arbeit an einem Ticket immer angeben."},
    "work_purpose": {"type": "string", "description": "Für das Leistungsprotokoll: in wenigen Worten, was für den Kunden gemacht wird, z.B. 'Druckertreiber neu installiert'. Bei Kundenarbeit immer angeben, keine Passwörter."},
}
READ_WORDS = ("get_", "list_", "find_", "read_", "search_", "check_", "history", "version", "status", "ping_", "screenshot", "_trace", "validate_")
MAX_QUEUE = 5000
BATCH = 100

_queue: queue.Queue = queue.Queue(MAX_QUEUE)
_worker: threading.Thread | None = None
_lock = threading.Lock()
_source = "mcp"
_area = "support"
_writes: frozenset[str] | None = None
TARGET_IDS: dict[str, str] = {}  # Feld -> Vorsatz, für Ziele, die nur eine Nummer sind (z.B. "sim:123")


def enabled() -> bool:
    return bool(os.environ.get("WORKLOG_URL", "").strip())


def configure(source: str, area: str = "support", writes: Any = None) -> None:
    """source = Name des Dienstes, area = support | hosting | doku (Text des Vorschlags).
    writes = Namen der Tools, die etwas ausführen (alle anderen lesen nur); ohne Angabe wird es aus
    Annotationen, confirm-Parameter und Namen abgeleitet."""
    global _source, _area, _writes
    _source, _area, _writes = source, area, frozenset(writes) if writes is not None else None


def _text(value: Any, limit: int) -> str:
    return re.sub(r"\s+", " ", str(value)).strip()[:limit]


def _field(result: Any, *names: str) -> Any:
    if isinstance(result, dict):
        for name in names:
            if result.get(name):
                return result[name]
    return None


def _targets(arguments: dict, result: Any) -> list[str]:
    out: list[str] = []
    host = _field(result, "hostname") or arguments.get("agent") or arguments.get("hostname")
    if host:
        out.append(host)
    client, site = _field(result, "client"), _field(result, "site")
    if isinstance(client, str):
        if isinstance(site, str):
            out.append(f"{client}/{site}")
        out.append(client)
    for key in TARGET_KEYS:
        value = arguments.get(key)
        if key == "path":  # nur der oberste Ordner, und nur wo der Pfad für den Kunden steht
            value = value.split("/")[0] if _area == "doku" and isinstance(value, str) else None
        if isinstance(value, (str, int)) and not isinstance(value, bool) and str(value).strip():
            out.append(value)
    for key, prefix in TARGET_IDS.items():
        if isinstance(arguments.get(key), (int, str)) and str(arguments[key]).strip():
            out.append(f"{prefix}:{arguments[key]}")
    seen: list[str] = []
    for value in (_text(v, 200) for v in out):
        if value and value not in seen:
            seen.append(value)
    return seen


def _detail(arguments: dict, result: Any = None) -> str:
    parts = [_text(_field(result, "action", "kind", "operation") or "", 80)] + [_text(arguments[k], 120) for k in DETAIL_KEYS if isinstance(arguments.get(k), (str, int)) and not isinstance(arguments.get(k), bool)]
    return " · ".join(p for p in parts if p)[:300]


def writes_possible(name: str, read_only: bool | None, confirm_param: bool) -> bool:
    """Kann das Tool etwas ausführen? Nur diese Tools erhalten die Felder aus EXTRA."""
    if read_only:
        return False
    if _writes is not None:
        return name in _writes
    return confirm_param or not (name.startswith("prepare_") or any(p in name for p in READ_WORDS))


def extend_schema(schema: Any) -> None:
    """EXTRA in ein Eingabeschema aufnehmen (an Ort und Stelle, mehrfach aufrufbar)."""
    if enabled() and isinstance(schema, dict):
        props = schema.setdefault("properties", {})
        for key, spec in EXTRA.items():
            props.setdefault(key, dict(spec))


def with_extra(list_tools: Any) -> Any:
    """Für Lowlevel-Server: list_tools-Funktion, deren ausführende Tools die Felder aus EXTRA erhalten."""
    @functools.wraps(list_tools)
    async def wrapper() -> Any:
        tools = await list_tools()
        for tool in tools:
            props = (tool.inputSchema or {}).get("properties", {})
            if writes_possible(tool.name, None, bool({"confirm", "confirmed"} & set(props))):
                extend_schema(tool.inputSchema)
        return tools

    return wrapper


def split(arguments: dict | None) -> tuple[dict, dict]:
    """Argumente des Tools und die Felder aus EXTRA trennen."""
    arguments = arguments or {}
    return {k: v for k, v in arguments.items() if k not in EXTRA}, {k: arguments[k] for k in EXTRA if arguments.get(k) not in (None, "")}


def kind_of(name: str, arguments: dict, read_only: bool | None, confirm_param: bool, result: Any = None) -> str:
    """read = nur gelesen, preview = Vorschau oder Plan, write = ausgeführt."""
    if read_only or (_writes is not None and name not in _writes and not name.startswith("prepare_")):
        return "read"
    flags = [arguments[k] for k in ("confirm", "confirmed") if k in arguments]
    if isinstance(result, dict) and result.get("preview") is True:
        return "preview"
    if confirm_param or flags:
        return "write" if True in flags else "preview"
    if name.startswith("prepare_"):
        return "preview"
    if read_only is None and any(p in name for p in READ_WORDS):
        return "read"
    return "write"


def record(name: str, arguments: dict | None, *, kind: str, ok: bool = True, result: Any = None, log_only: bool = False, extra: dict | None = None) -> None:
    """Einen Aufruf melden. Wirft nie."""
    if not enabled():
        return
    try:
        arguments = arguments or {}
        item = {
            "ref": f"{_source}-{uuid.uuid4().hex}" if kind == "write" else "",
            "tool": name,
            "kind": kind,
            "result": "ok" if ok else "error",
            "at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "targets": _targets(arguments, result),
            "detail": _detail(arguments, result) if kind == "write" else "",
        }
        ticket = re.sub(r"\D", "", str((extra or {}).get("work_ticket", "")))[:20]
        purpose = _text((extra or {}).get("work_purpose", ""), 200)
        if ticket:
            item["ticket"] = ticket
        if purpose and kind == "write":
            item["purpose"] = purpose
        if log_only:
            item["log_only"] = True
        _queue.put_nowait(item)
        _start()
    except queue.Full:
        logger.error("Protokoll: Warteschlange voll, Meldung verworfen (%s)", name)
    except Exception as exc:  # noqa: BLE001 - das Protokoll darf kein Tool stören
        logger.warning("Protokoll: %s", type(exc).__name__)


def _start() -> None:
    global _worker
    with _lock:
        if _worker is None or not _worker.is_alive():
            _worker = threading.Thread(target=_run, name="worklog", daemon=True)
            _worker.start()


def _send(items: list[dict]) -> bool:
    """True = angenommen oder endgültig abgelehnt, False = später erneut versuchen."""
    try:
        with open(os.environ.get("WORKLOG_TOKEN_FILE", ""), encoding="utf-8") as f:
            token = f.read().strip()
        body = json.dumps({"event": "activity", "source": _source, "area": _area, "items": items}).encode()
        req = urllib.request.Request(  # noqa: S310 - feste Adresse aus der Umgebung
            os.environ["WORKLOG_URL"].strip().rstrip("/") + "/work", data=body, method="POST",
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"})
        with urllib.request.urlopen(req, timeout=10) as res:  # noqa: S310
            res.read()
        return True
    except urllib.error.HTTPError as exc:
        if exc.code == 400:
            logger.error("Protokoll: Meldung abgelehnt (400), %d verworfen", len(items))
            return True
        logger.warning("Protokoll: HTTP %s, neuer Versuch folgt", exc.code)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Protokoll: %s, neuer Versuch folgt", type(exc).__name__)
    return False


def _run() -> None:
    while True:
        items = [_queue.get()]
        time.sleep(0.5)  # kurze Bündelung
        while len(items) < BATCH:
            try:
                items.append(_queue.get_nowait())
            except queue.Empty:
                break
        delay = 5
        while not _send(items):
            time.sleep(delay)
            delay = min(delay * 2, 300)
        for _ in items:
            _queue.task_done()


def install(mcp: Any, source: str, area: str = "support", writes: Any = None) -> None:
    """In FastMCP bzw. MCPServer einhängen: erfasst jeden Aufruf jedes Tools an einer Stelle."""
    configure(source, area, writes)
    manager = mcp._tool_manager
    original, original_list = manager.call_tool, manager.list_tools

    def traits(tool: Any) -> tuple[bool | None, bool]:
        ann = getattr(tool, "annotations", None)
        read_only = getattr(ann, "readOnlyHint", None)
        if read_only is None:
            read_only = getattr(ann, "read_only_hint", None)
        schema = getattr(tool, "parameters", None) or {}
        return read_only, bool({"confirm", "confirmed"} & set(schema.get("properties", {})))

    @functools.wraps(original_list)
    def list_tools(*args: Any, **kwargs: Any) -> Any:
        tools = original_list(*args, **kwargs)
        for tool in tools:
            if writes_possible(tool.name, *traits(tool)):
                extend_schema(getattr(tool, "parameters", None))
        return tools

    @functools.wraps(original)
    async def call_tool(name: str, arguments: dict, *args: Any, **kwargs: Any) -> Any:
        read_only, has_confirm = traits(manager.get_tool(name))
        arguments, extra = split(arguments)
        raw: Any = None
        try:
            raw = await original(name, arguments, *args, **kwargs)
        except Exception:
            record(name, arguments, kind=kind_of(name, arguments, read_only, has_confirm), ok=False, extra=extra)
            raise
        data = plain(raw)
        record(name, arguments, kind=kind_of(name, arguments, read_only, has_confirm, data), result=data, extra=extra)
        return raw

    manager.list_tools = list_tools
    manager.call_tool = call_tool


def plain(raw: Any) -> Any:
    """Strukturiertes Ergebnis (dict) aus der Antwort des SDK, sonst None."""
    structured = getattr(raw, "structured_content", None) or getattr(raw, "structuredContent", None)
    if structured is None and isinstance(raw, tuple) and len(raw) == 2:
        structured = raw[1]
    if structured is None:
        content = getattr(raw, "content", None) or (raw if isinstance(raw, (list, tuple)) else [])
        text = getattr(content[0], "text", None) if content else None
        if isinstance(text, str) and text.startswith("{") and len(text) < 200_000:
            try:
                structured = json.loads(text)
            except ValueError:
                structured = None
    if isinstance(raw, dict):
        structured = raw
    if isinstance(structured, dict) and set(structured) == {"result"} and isinstance(structured["result"], dict):
        structured = structured["result"]
    return structured if isinstance(structured, dict) else None
