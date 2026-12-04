from marrow import search


def test_segment_cjk_unigram_and_bigram():
    assert search.segment("海邊，看見") == ("海 邊 看 見", "海邊 看見")


def test_segment_single_char_run_in_bigram_column():
    assert search.segment("海。") == ("海", "海")


def test_segment_latin_kept_both_columns():
    assert search.segment("讀Hyena書") == ("讀 hyena 書", "讀 hyena 書")


def test_query_expr_two_chars_uses_bigram():
    assert search.query_expr("海邊") == ("bi", '"海邊"')


def test_query_expr_single_char_uses_unigram():
    assert search.query_expr("海") == ("uni", '"海"')


def test_query_expr_mixed_single_run_falls_back_to_unigram():
    assert search.query_expr("海，看見") == ("uni", '"海" "看" "見"')


def test_query_expr_escapes_fts_syntax():
    assert search.query_expr('a"b OR NEAR(') == ("bi", '"a" "b" "or" "near"')


def test_query_expr_punct_only_is_none():
    assert search.query_expr("「……」 ") is None


import pytest

from marrow import db, repo


def doc(kind, text):
    return {"kind": kind, "story_id": 1, "slug": "s", "session": None, "seq": None, "text": text, "at": 1.0}


@pytest.fixture
def mini():
    c = db.connect("sqlite:///:memory:")
    db.migrate(c, None)
    sid = repo.ensure_story(c, "mini", "燈", 1.0)
    old, _ = repo.add_source_version(c, sid, "舊稿裡的燈。", 1.0)
    svid, _ = repo.add_source_version(c, sid, "他走進門。桌上那盞燈還亮著。", 2.0)
    did = repo.ensure_discussion(c, sid, "s1", "web", None, 3.0)
    repo.add_utterance(c, did, 1, "user", "那盞燈是誰留的", 3.0, "web", [], None)
    repo.add_utterance(c, did, 2, "assistant", "燈像在等人", 4.0, "web", [], None)
    repo.add_utterance(c, did, 3, "system", "燈 system", 4.5, "web", [], None)
    repo.add_digest(c, did, "聊了燈的來歷", 2, 5.0)
    notes = {"slug": "mini", "read": "等待落空", "one_line": "燈太早關",
             "points": [{"kind": "opinion", "title": "收尾", "quotes": ["燈"], "refs": [],
                         "body": "關燈太快", "question": "站多久?"}]}
    aid, _ = repo.add_artifact(c, sid, svid, "notes", 1, notes, {}, 6.0)
    repo.set_current(c, sid, "notes", aid)
    free = repo.ensure_discussion(c, None, "s2", "web", None, 7.0)
    repo.add_utterance(c, free, 1, "user", "不綁作品的燈", 7.0, "web", [], None)
    yield c
    c.close()


def test_change_marker_moves_on_write(mini):
    before = db.change_marker(mini)
    mini.execute("INSERT INTO setting (key, value) VALUES ('x', '1')")
    assert db.change_marker(mini) != before


def test_search_docs_kinds_and_scope(mini):
    docs = repo.search_docs(mini)
    by = {(d["kind"], d["session"], d["seq"]): d for d in docs}
    assert by[("source", None, None)]["text"] == "他走進門。桌上那盞燈還亮著。"
    assert by[("source", None, None)]["at"] == 2.0 and by[("source", None, None)]["slug"] == "mini"
    assert ("utterance", "s1", 1) in by and ("utterance", "s1", 2) in by and ("utterance", "s1", 3) not in by
    assert by[("digest", "s1", None)]["text"] == "聊了燈的來歷"
    assert by[("notes", None, None)]["text"] == "等待落空\n燈太早關\n收尾\n關燈太快\n站多久?"
    free = by[("utterance", "s2", 1)]
    assert free["slug"] is None and free["story_id"] is None
    assert len(docs) == 6


def test_search_docs_skips_null_note_fields(mini):
    body = {"slug": "mini", "read": "讀", "one_line": "一句",
            "points": [{"kind": "moved", "title": "標", "quotes": ["燈"], "refs": [], "body": "內", "question": None}]}
    sid = repo.story_by_slug(mini, "mini")["id"]
    svid = repo.latest_source_version(mini, sid)["id"]
    aid, _ = repo.add_artifact(mini, sid, svid, "notes", 1, body, {}, 8.0)
    repo.set_current(mini, sid, "notes", aid)
    assert [d["text"] for d in repo.search_docs(mini) if d["kind"] == "notes"] == ["讀\n一句\n標\n內"]


def test_search_docs_archive(mini):
    repo.archive_discussion(mini, 1, 9.0)
    kinds = {(d["kind"], d["session"]) for d in repo.search_docs(mini)}
    assert ("utterance", "s1") not in kinds and ("digest", "s1") not in kinds
    repo.unarchive_discussion(mini, 1)
    repo.archive_story(mini, 1, 9.0)
    assert [d["session"] for d in repo.search_docs(mini)] == ["s2"]


def test_fts_match_rejects_unknown_column():
    idx = db.fts_index([("海", "海")])
    with pytest.raises(ValueError):
        db.fts_match(idx, "body", '"海"', 5)


def test_index_candidate_rejected_by_locate():
    assert search.build([doc("source", "又或是。是一")]).search("又或是一", "author") == []


def test_index_punct_only_query_returns_empty():
    assert search.build([doc("source", "海")]).search("……", "author") == []


def test_index_multi_term_each_must_locate():
    docs = [doc("source", "海很安靜。鬣狗在笑"), doc("source", "海很安靜")]
    hits = search.build(docs).search("海 鬣狗", "author")
    assert len(hits) == 1 and hits[0]["mark"] == [0, 1]


def test_index_ascii_case_insensitive():
    assert search.build([doc("source", "讀Hyena書")]).search("hyena", "author")


def test_index_finds_two_char_word_ranked_by_frequency():
    docs = [doc("utterance", "海邊的父親，父親的海邊"), doc("source", "他走到海邊。")]
    hits = search.build(docs).search("海邊", "author")
    assert [h["kind"] for h in hits] == ["utterance", "source"]
    assert hits[0]["score"] > 0


def test_index_single_char_query():
    assert search.build([doc("source", "海很安靜")]).search("海", "author")[0]["mark"] == [0, 1]


def test_index_snippet_pad_and_mark():
    text = "甲" * 50 + "海邊" + "乙" * 50
    h = search.build([doc("source", text)]).search("海邊", "author")[0]
    assert h["snippet"] == "…" + "甲" * 30 + "海邊" + "乙" * 30 + "…" and h["mark"] == [31, 33]
    assert "text" not in h and h["slug"] == "s"


def test_index_tolerates_punct_and_space_variation():
    assert search.build([doc("source", "海邊, 看見")]).search("海邊，看見", "author")


def test_companion_scope_excludes_notes():
    docs = [doc("notes", "海邊很重要"), doc("source", "海邊")]
    assert [h["kind"] for h in search.build(docs).search("海邊", "companion")] == ["source"]


def test_unknown_consumer_raises():
    with pytest.raises(ValueError):
        search.build([]).search("海", "reviewer")


def test_limit_respected():
    hits = search.build([doc("source", "海邊") for _ in range(30)]).search("海邊", "author", limit=5)
    assert len(hits) == 5


def test_empty_index_returns_empty():
    assert search.build([]).search("海", "author") == []


def test_ext_b_char_indexed_and_searchable():
    assert search.segment("𪜶阿母") == ("𪜶 阿 母", "𪜶阿 阿母")
    h = search.build([doc("source", "伊講𪜶阿母毋來")]).search("𪜶", "author")
    assert h and h[0]["mark"] == [2, 3]


def test_snippet_no_ellipsis_when_whole_text_fits():
    h = search.build([doc("source", "他走到海邊。")]).search("海邊", "author")[0]
    assert h["snippet"] == "他走到海邊。" and h["mark"] == [3, 5]


def test_bigram_bridges_line_break():
    h = search.build([doc("source", "海\n邊的燈")]).search("海邊", "author")
    assert h and h[0]["snippet"][slice(*h[0]["mark"])] == "海\n邊"


def test_romanization_and_fullwidth_match():
    docs = [doc("source", "伊講Tâi-gí真好"), doc("source", "ＡＢＣ書")]
    idx = search.build(docs)
    h = idx.search("TÂI", "author")
    assert h and h[0]["snippet"][slice(*h[0]["mark"])] == "Tâi"
    h = idx.search("abc", "author")
    assert h and h[0]["snippet"][slice(*h[0]["mark"])] == "ＡＢＣ"


def test_markdown_stripped_from_chat_but_not_source():
    docs = [doc("utterance", "## 標題\n- **這故事給了**的\n> 引`燈`\n---\n1. 好"), doc("source", "**海**")]
    idx = search.build(docs)
    assert idx.search("給了", "author")[0]["snippet"] == "標題\n這故事給了的\n引燈\n\n好"
    assert idx.search("海", "author")[0]["snippet"] == "**海**"
