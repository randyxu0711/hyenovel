"""全文搜尋:作者畫面那一路(唯讀,不花額度)。"""
import logging

from fastapi import APIRouter, Query, Request

from den.routes.common import ApiError
from den.views import _title
from marrow.search import LIMIT_DEFAULT, LIMIT_MAX, QUERY_MAX

log = logging.getLogger("hyenovel")
router = APIRouter()


@router.get("/search")
async def get_search(request: Request, q: str = "",
                     limit: int = Query(default=LIMIT_DEFAULT, ge=1, le=LIMIT_MAX)):
    q = q.strip()
    if not q or len(q) > QUERY_MAX:
        log.info("event=reject where=search reason=bad-query chars=%s", len(q))
        raise ApiError(422, "bad-query", "查詢是空的或太長")
    conn = request.app.state.mgr.conn
    hits = request.app.state.search_cache.index(conn).search(q, "author", limit)
    for h in hits:
        h["title"] = None if h["story_id"] is None else _title(conn, h["story_id"])
    return {"hits": hits}
