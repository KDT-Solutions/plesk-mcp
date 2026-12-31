"""GET /ha: nur freigegebene Adressen, nie über einen Proxy, keine Details bei Fehlern."""

import os
import sys

import pytest
from starlette.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402

ROWS = "101\twc-partial-shipped\t2026-01-02\t120.50000000\n105\twc-processing\t2026-01-05\t80.00000000\n"


@pytest.fixture
def shop(monkeypatch):
    calls = []
    monkeypatch.setattr(server, "_MCP_API_KEY", "test-mcp-api-key-0123456789abcdef")
    monkeypatch.setattr(server, "_HA_ALLOWED_IPS", {"192.0.2.10"})
    monkeypatch.setattr(server, "_HA_TOKEN", "")
    monkeypatch.setattr(server, "_HA_SHOP_DB", "shop_db")
    monkeypatch.setattr(server, "_HA_SHOP_PREFIX", "wp_")
    monkeypatch.setattr(server, "_ha_cache", {"at": None, "data": None})
    monkeypatch.setattr(server, "_mysql_exec", lambda sql, **k: calls.append((sql, k)) or ROWS)
    return calls


def client(ip="192.0.2.10"):
    return TestClient(server._build_http_app(), base_url="http://192.0.2.1", client=(ip, 1234))


def test_lists_open_orders_and_caches(shop):
    with client() as c:
        data = c.get("/ha").json()
        c.get("/ha")
    assert data["anzahl"] == 2
    assert data["bestellungen"][0] == {"nr": 101, "status": "teilweise versendet", "datum": "2026-01-02", "betrag": 120.5}
    assert len(shop) == 1 and "`wp_wc_orders`" in shop[0][0]


def test_no_open_orders(shop, monkeypatch):
    monkeypatch.setattr(server, "_mysql_exec", lambda sql, **k: "")
    with client() as c:
        assert c.get("/ha").json() == {"anzahl": 0, "bestellungen": []}


@pytest.mark.parametrize("header", ["X-Forwarded-For", "X-Real-IP", "Forwarded"])
def test_never_through_a_proxy(shop, header):
    with client() as c:
        assert c.get("/ha", headers={header: "192.0.2.10"}).status_code == 401
    assert shop == []


def test_locked_for_others(shop, monkeypatch):
    with client("192.0.2.11") as c:
        assert c.get("/ha").status_code == 401
    with client() as c:
        assert c.post("/ha").status_code == 401 and c.get("/ha/").status_code == 401
    monkeypatch.setattr(server, "_HA_SHOP_DB", "")
    with client() as c:
        assert c.get("/ha").status_code == 401
    assert shop == []


def test_token_in_addition_to_the_address(shop, monkeypatch):
    monkeypatch.setattr(server, "_HA_TOKEN", "test-token")
    good = {"Authorization": "Bearer test-token"}
    with client("192.0.2.11") as c:
        assert c.get("/ha", headers=good).status_code == 401
    with client() as c:
        assert c.get("/ha").status_code == 401
        assert c.get("/ha", headers={"Authorization": "Bearer falsch"}).status_code == 401
        assert shop == []
        assert c.get("/ha", headers=good).status_code == 200
        assert c.get("/mcp", headers=good).status_code == 401


def test_error_without_details(shop, monkeypatch):
    monkeypatch.setattr(server, "_mysql_exec", lambda sql, **k: "ERROR 1045 geheim")
    with client() as c:
        r = c.get("/ha")
    assert r.status_code == 502 and r.json() == {"error": "unavailable"}
