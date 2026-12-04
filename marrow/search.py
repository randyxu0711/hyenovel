import re

from marrow import db, gate

_RUN = re.compile(r"([㐀-鿿豈-﫿\U00020000-\U0003ffff]+)|([A-Za-z0-9]+)")


def _runs(text):
    for m in _RUN.finditer(text):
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
_UPPER = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")


def _ascii_lower(s):
    return s.translate(_UPPER)


class Index:
    def __init__(self, docs):
        self.docs = docs
        self.fts = db.fts_index([segment(d["text"]) for d in docs])

    def search(self, q, consumer, limit=LIMIT_DEFAULT):
        if consumer not in KINDS:
            raise ValueError(consumer)
        expr = query_expr(q)
        if expr is None:
            return []
        terms = [_ascii_lower(t) for t in q.split() if query_expr(t)]
        hits = []
        for rowid, rank in db.fts_match(self.fts, *expr, len(self.docs)):
            d = self.docs[rowid - 1]
            if d["kind"] not in KINDS[consumer]:
                continue
            text = _ascii_lower(d["text"])
            spans = [gate.locate(t, text) for t in terms]
            if None in spans:
                continue
            s, e = spans[0]
            lo = max(0, s - PAD)
            hits.append({k: d[k] for k in ("kind", "story_id", "slug", "session", "seq", "at")}
                        | {"score": -rank, "snippet": d["text"][lo:e + PAD], "mark": [s - lo, e - lo]})
            if len(hits) == limit:
                break
        return hits


def build(docs):
    return Index(docs)
