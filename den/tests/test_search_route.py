"""全文搜尋 API:作者範圍、標題、拒絕、封存與編輯即時反映、快取失效。"""
import logging

import pytest
from fastapi.testclient import TestClient

from den import app as den_app
from den.search import Cache
from den.views import _title
from den.tests.test_app import Run, _auth
from marrow import db, repo


@pytest.fixture
def client(data):
    url, d = data
    conn = db.connect(url)
    with conn:
        sid = repo.story_by_slug(conn, "mini")["id"]
        did = repo.ensure_discussion(conn, sid, "s1", "web", None, 1.0)
        repo.add_utterance(conn, did, 1, "user", "燈為什麼亮著", 2.0, "web", [], None)
        repo.add_utterance(conn, did, 2, "assistant", "舊字回覆", 3.0, "web", [], None)
    conn.close()
    with TestClient(den_app.create_app(url, d, run_factory=Run()), base_url="http://127.0.0.1") as c:
        c.headers.update(_auth(d))
        c.url = url
        yield c


def _kinds(c, q):
    r = c.get("/api/search", params={"q": q})
    assert r.status_code == 200, r.text
    return [(h["kind"], h["session"]) for h in r.json()["hits"]]


def test_search_route_returns_titled_hits(client):
    hits = client.get("/api/search", params={"q": "盞燈"}).json()["hits"]
    assert hits[0]["kind"] == "source" and hits[0]["slug"] == "mini"
    conn = db.connect(client.url)
    assert hits[0]["title"] == _title(conn, hits[0]["story_id"])
    conn.close()
    assert hits[0]["snippet"][slice(*hits[0]["mark"])] == "盞燈"


def test_search_route_untitled_when_unbound(client):
    conn = db.connect(client.url)
    with conn:
        free = repo.ensure_discussion(conn, None, "free", "web", None, 1.0)
        repo.add_utterance(conn, free, 1, "user", "不綁作品的鬣狗", 2.0, "web", [], None)
    hit = client.get("/api/search", params={"q": "鬣狗"}).json()["hits"][0]
    assert hit["title"] is None and hit["session"] == "free"


def test_search_route_bad_query(client, caplog):
    with caplog.at_level(logging.INFO):
        r = client.get("/api/search", params={"q": "  "})
    assert r.status_code == 422 and r.json()["code"] == "bad-query"
    assert "where=search reason=bad-query" in caplog.text
    assert client.get("/api/search", params={"q": "海" * 101}).json()["code"] == "bad-query"
    assert client.get("/api/search", params={"q": "海", "limit": 51}).status_code == 422


def test_search_route_limit(client):
    assert len(client.get("/api/search", params={"q": "燈", "limit": 1}).json()["hits"]) == 1


def test_search_route_fts_syntax_literal(client):
    assert client.get("/api/search", params={"q": 'NEAR( "*'}).status_code == 200
    assert client.get("/api/search", params={"q": "……"}).json() == {"hits": []}


def test_search_reflects_archive_and_edit(client):
    conn = db.connect(client.url)
    sid = repo.story_by_slug(conn, "mini")["id"]
    did = repo.discussion_by_session(conn, "s1")["id"]
    assert ("source", None) in _kinds(client, "盞燈")
    with conn:
        repo.archive_story(conn, sid, 9.0)
    assert _kinds(client, "盞燈") == []
    with conn:
        repo.unarchive_story(conn, sid)
    assert ("source", None) in _kinds(client, "盞燈")
    with conn:
        repo.edit_reply(conn, did, 2, "新字回覆", 9.0)
    assert _kinds(client, "新字") == [("utterance", "s1")] and _kinds(client, "舊字") == []
    with conn:
        repo.archive_discussion(conn, did, 9.0)
    assert _kinds(client, "新字") == []


def test_search_sees_external_writer(client):
    assert _kinds(client, "鬣狗") == []
    other = db.connect(client.url)
    with other:
        free = repo.ensure_discussion(other, None, "ext", "web", None, 1.0)
        repo.add_utterance(other, free, 1, "user", "外面寫的鬣狗", 2.0, "web", [], None)
    other.close()
    assert _kinds(client, "鬣狗") == [("utterance", "ext")]


def test_cache_reuses_index_until_write(conn):
    cache = Cache()
    a = cache.index(conn)
    assert cache.index(conn) is a
    repo.ensure_story(conn, "y", "y", 1.0)
    assert cache.index(conn) is not a


def test_cache_catches_write_during_rebuild(conn, monkeypatch):
    from den import search as den_search
    real = repo.search_docs
    calls = []

    def racing(c):
        docs = real(c)
        if not calls:
            repo.ensure_story(c, "late", "late", 1.0)
        calls.append(1)
        return docs
    monkeypatch.setattr(den_search.repo, "search_docs", racing)
    cache = Cache()
    a = cache.index(conn)
    assert cache.index(conn) is not a
