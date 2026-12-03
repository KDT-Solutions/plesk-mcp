"""Tests für die Validierung von wp_comment_list/wp_comment_moderate (ohne Serverzugriff)."""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import server  # noqa: E402


def test_ids_ok_and_dedup():
    assert server._wp_comment_ids([295, 3, 295]) == [295, 3]
    assert server._wp_comment_ids(7) == [7]


@pytest.mark.parametrize("ids", [[], [0], [-1], ["295"], [True], list(range(1, 202))])
def test_ids_rejected(ids):
    with pytest.raises(ValueError):
        server._wp_comment_ids(ids)


def test_counts_parse():
    out = "approved:        12\nspam:            3\ntrash:           0\npost-trashed:    0\nall:             15\nmoderated:       1\ntotal_comments:  15\n"
    c = server._wp_comment_counts(out)
    assert c["approved"] == 12 and c["moderated"] == 1 and c["total_comments"] == 15


def test_view_shortens_content():
    c = {"comment_ID": "295", "comment_post_ID": "10", "comment_approved": "0",
         "comment_author": "x", "comment_content": "a  b\n" * 200}
    v = server._wp_comment_view(c)
    assert v["id"] == 295 and v["status"] == "0" and v["inhalt"].endswith("…")
    assert len(v["inhalt"]) == 301


def test_action_and_status_validation():
    with pytest.raises(ValueError, match="action"):
        server.wp_comment_moderate("example.com", "httpdocs", [1], action="nuke")
    with pytest.raises(ValueError, match="status"):
        server.wp_comment_list("example.com", "httpdocs", status="pending")
    with pytest.raises(ValueError, match="limit"):
        server.wp_comment_list("example.com", "httpdocs", limit=0)


def test_delete_is_only_action_with_force():
    assert server._WP_COMMENT_ACTIONS["delete"][-1] == "--force"
    assert all("--force" not in v for k, v in server._WP_COMMENT_ACTIONS.items() if k != "delete")


def test_view_type_and_rating():
    c = {"comment_ID": "12", "comment_post_ID": "3", "comment_approved": "0", "comment_type": "review",
         "comment_content": "", "rating": 5}
    v = server._wp_comment_view(c)
    assert v["typ"] == "review" and v["bewertung"] == 5
    v = server._wp_comment_view({"comment_ID": "1", "comment_type": ""})
    assert v["typ"] == "comment" and "bewertung" not in v


def test_type_validation():
    with pytest.raises(ValueError, match="type"):
        server.wp_comment_list("example.com", "httpdocs", type="order_note")


def test_add_ratings_only_reviews(monkeypatch):
    seen = {}

    def fake_eval(client, ctx, wp_dir, php, stdin_data=None):
        seen["php"] = php
        return {"12": 4, "13": 9}

    monkeypatch.setattr(server, "_wp_eval", fake_eval)
    rows = [{"comment_ID": "12", "comment_type": "review"}, {"comment_ID": "13", "comment_type": "review"},
            {"comment_ID": "14", "comment_type": "comment"}]
    server._wp_comment_add_ratings(None, {}, "/x", rows)
    assert "array(12,13)" in seen["php"] and "14" not in seen["php"]
    assert rows[0]["rating"] == 4 and "rating" not in rows[1] and "rating" not in rows[2]
    seen.clear()
    server._wp_comment_add_ratings(None, {}, "/x", [{"comment_ID": "1", "comment_type": "comment"}])
    assert not seen
