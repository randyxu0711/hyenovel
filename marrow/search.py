import functools
import re
import unicodedata

from marrow import db, gate

_HAN = "\u3400-\u9fff\uf900-\ufaff\U00020000-\U0003ffff"
_RUN = re.compile(rf"([{_HAN}]+)|([0-9a-z\u00c0-\u024f\u0300-\u036f\u1e00-\u1eff\u207f]+)")
_GAP = re.compile(rf"(?<=[{_HAN}])\s+(?=[{_HAN}])")
_MD_LINE = re.compile(r"^[ \t]*(?:[-*_]{3,}[ \t]*$|#{1,6}[ \t]+|>[ \t]?|[-*+][ \t]+|\d+\.[ \t]+)", re.M)
_MD_INLINE = re.compile(r"\*\*|__|`")
_MARKDOWN_KINDS = ("utterance", "digest")


@functools.cache
def _fold_char(c):
    f = unicodedata.normalize("NFKC", c).casefold()
    return f if len(f) == 1 else c


def _fold(s):
    return "".join(_fold_char(c) for c in s)


def _plain(text):
    return _MD_INLINE.sub("", _MD_LINE.sub("", text))


def _runs(text):
    for m in _RUN.finditer(_fold(text)):
        yield m.group(1), m.group(2)


def segment(text):
    uni, bi = [], []
    for han, word in _runs(text):
        if word:
            uni.append(word)
            bi.append(word)
            continue
        uni.extend(han)
        bi.extend([han] if len(han) == 1 else [han[i:i + 2] for i in range(len(han) - 1)])
    return " ".join(uni), " ".join(bi)


def _quote(token):
    return '"' + token.replace('"', '""') + '"'


def query_expr(q):
    runs = list(_runs(q))
    if not runs:
        return None
    column = "uni" if any(han and len(han) == 1 for han, _ in runs) else "bi"
    uni, bi = segment(q)
    tokens = (uni if column == "uni" else bi).split()
    return column, " ".join(_quote(t) for t in tokens)


KINDS = {"author": frozenset({"source", "utterance", "digest", "notes"}),
         "companion": frozenset({"source", "utterance", "digest"})}
PAD = 30
QUERY_MAX = 100
LIMIT_DEFAULT = 20
LIMIT_MAX = 50


class Index:
    def __init__(self, docs):
        self.docs = [d | {"text": _plain(d["text"])} if d["kind"] in _MARKDOWN_KINDS else d for d in docs]
        self.fts = db.fts_index([segment(_GAP.sub("", d["text"])) for d in self.docs])

    def search(self, q, consumer, limit=LIMIT_DEFAULT):
        if consumer not in KINDS:
            raise ValueError(consumer)
        expr = query_expr(q)
        if expr is None:
            return []
        terms = [_fold(t) for t in q.split() if query_expr(t)]
        hits = []
        for rowid, rank in db.fts_match(self.fts, *expr, len(self.docs)):
            d = self.docs[rowid - 1]
            if d["kind"] not in KINDS[consumer]:
                continue
            text = d["text"]
            folded = _fold(text)
            spans = [gate.locate(t, folded) for t in terms]
            if None in spans:
                continue
            s, e = spans[0]
            lo, hi = max(0, s - PAD), min(len(text), e + PAD)
            lead = "…" if lo else ""
            snippet = lead + text[lo:hi] + ("…" if hi < len(text) else "")
            hits.append({k: d[k] for k in ("kind", "story_id", "slug", "session", "seq", "at")}
                        | {"score": -rank, "snippet": snippet, "mark": [s - lo + len(lead), e - lo + len(lead)]})
            if len(hits) == limit:
                break
        return hits


def build(docs):
    return Index(docs)
