"""全文搜尋索引快取:DB 沒有寫入就沿用,有就整份重建。"""
from marrow import db, repo, search


class Cache:
    def __init__(self):
        self._marker = None
        self._index = None

    def index(self, conn) -> search.Index:
        marker = db.change_marker(conn)
        if self._index is None or marker != self._marker:
            self._index = search.build(repo.search_docs(conn))
            self._marker = db.change_marker(conn)
        return self._index
