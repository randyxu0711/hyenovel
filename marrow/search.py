import re

_RUN = re.compile(r"([㐀-鿿豈-﫿]+)|([A-Za-z0-9]+)")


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
