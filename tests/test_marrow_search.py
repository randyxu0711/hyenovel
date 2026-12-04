from marrow import search


def test_segment_cjk_unigram_and_bigram():
    assert search.segment("海邊，看見") == ("海 邊 看 見", "海邊 看見")


def test_segment_single_char_run_in_bigram_column():
    assert search.segment("海。") == ("海", "海")


def test_segment_latin_kept_both_columns():
    assert search.segment("讀Hyena書") == ("讀 Hyena 書", "讀 Hyena 書")


def test_query_expr_two_chars_uses_bigram():
    assert search.query_expr("海邊") == ("bi", '"海邊"')


def test_query_expr_single_char_uses_unigram():
    assert search.query_expr("海") == ("uni", '"海"')


def test_query_expr_mixed_single_run_falls_back_to_unigram():
    assert search.query_expr("海，看見") == ("uni", '"海" "看" "見"')


def test_query_expr_escapes_fts_syntax():
    assert search.query_expr('a"b OR NEAR(') == ("bi", '"a" "b" "OR" "NEAR"')


def test_query_expr_punct_only_is_none():
    assert search.query_expr("「……」 ") is None
