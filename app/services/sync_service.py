"""同步服务：处理 push/pull"""
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.article_repo import ArticleRepository
from app.repositories.favorite_repo import FavoriteRepository
from app.repositories.reading_progress_repo import ReadingProgressRepository
from app.repositories.vocabulary_repo import VocabularyRepository
from app.schemas.sync import (
    SyncChange,
    SyncConflictItem,
    SyncMergedItem,
    SyncPullResult,
    SyncPushResult,
)

ARTICLE = "articles"
PROGRESS = "reading_progress"
VOCAB = "vocabulary"
FAVORITE = "favorites"


def _row_to_dict(row) -> dict[str, Any]:
    """把 ORM row 转成 JSON-friendly dict（含时间 ISO 化）"""
    d = {}
    for c in row.__table__.columns:
        v = getattr(row, c.name)
        if isinstance(v, datetime):
            v = v.replace(tzinfo=timezone.utc).isoformat() if v.tzinfo is None else v.isoformat()
        d[c.name] = v
    return d


class SyncService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.article = ArticleRepository(session)
        self.progress = ReadingProgressRepository(session)
        self.vocab = VocabularyRepository(session)
        self.favorite = FavoriteRepository(session)

    async def push(self, user_id: int, changes: list[SyncChange]) -> SyncPushResult:
        merged: list[SyncMergedItem] = []
        conflicts: list[SyncConflictItem] = []

        for ch in changes:
            payload = ch.payload
            client_version = ch.version or 1
            try:
                if ch.table == PROGRESS:
                    row, ok = await self.progress.upsert(
                        user_id=user_id,
                        article_id=int(payload.get("article_id", 0)),
                        payload=payload,
                        client_version=client_version,
                    )
                    if ok:
                        merged.append(
                            SyncMergedItem(
                                table=ch.table,
                                record_id=ch.record_id,
                                server_id=row.id,
                                version=row.version,
                            )
                        )
                    else:
                        conflicts.append(
                            SyncConflictItem(
                                table=ch.table,
                                record_id=ch.record_id,
                                server_record=_row_to_dict(row),
                                version=row.version,
                            )
                        )

                elif ch.table == VOCAB:
                    if ch.operation == "delete" and payload.get("id"):
                        from app.models.vocabulary import Vocabulary

                        vocab = await self.vocab.get_by_id(int(payload["id"]))
                        if vocab and vocab.user_id == user_id:
                            await self.vocab.delete(vocab)
                        merged.append(
                            SyncMergedItem(
                                table=ch.table,
                                record_id=ch.record_id,
                                server_id=int(payload["id"]),
                                version=client_version,
                            )
                        )
                    else:
                        row, ok = await self.vocab.upsert(
                            user_id=user_id,
                            payload=payload,
                            client_version=client_version,
                        )
                        merged.append(
                            SyncMergedItem(
                                table=ch.table,
                                record_id=ch.record_id,
                                server_id=row.id,
                                version=row.version,
                            )
                        )

                elif ch.table == FAVORITE:
                    if ch.operation == "delete" and payload.get("id"):
                        from app.models.favorite import Favorite

                        fav = await self.favorite.get_by_id(int(payload["id"]))
                        if fav and fav.user_id == user_id:
                            await self.favorite.delete(fav)
                        merged.append(
                            SyncMergedItem(
                                table=ch.table,
                                record_id=ch.record_id,
                                server_id=int(payload["id"]),
                                version=client_version,
                            )
                        )
                    else:
                        row, ok = await self.favorite.upsert(
                            user_id=user_id,
                            payload=payload,
                            client_version=client_version,
                        )
                        if ok:
                            merged.append(
                                SyncMergedItem(
                                    table=ch.table,
                                    record_id=ch.record_id,
                                    server_id=row.id,
                                    version=row.version,
                                )
                            )
                        else:
                            conflicts.append(
                                SyncConflictItem(
                                    table=ch.table,
                                    record_id=ch.record_id,
                                    server_record=_row_to_dict(row),
                                    version=row.version,
                                )
                            )

                else:
                    # 未知表忽略
                    continue
            except Exception as e:
                # 解析失败不阻塞整批
                conflicts.append(
                    SyncConflictItem(
                        table=ch.table,
                        record_id=ch.record_id,
                        server_record={"error": str(e)},
                        version=client_version,
                    )
                )

        return SyncPushResult(merged=merged, conflicts=conflicts)

    async def pull(
        self, user_id: int, last_sync_times: dict[str, str | None]
    ) -> SyncPullResult:
        def parse(key: str):
            v = last_sync_times.get(key)
            if not v:
                return None
            try:
                return datetime.fromisoformat(v.replace("Z", "+00:00"))
            except Exception:
                return None

        since_articles = parse(ARTICLE)
        since_progress = parse(PROGRESS)
        since_vocab = parse(VOCAB)
        since_fav = parse(FAVORITE)

        articles = await self.article.get_updated_since(since_articles)
        progress = await self.progress.list_updated_since_user(
            user_id, since_progress
        )
        vocab = await self.vocab.list_updated_since_user(user_id, since_vocab)
        fav = await self.favorite.list_updated_since_user(user_id, since_fav)

        return SyncPullResult(
            articles=[_row_to_dict(a) for a in articles],
            reading_progress=[_row_to_dict(p) for p in progress],
            vocabulary=[_row_to_dict(v) for v in vocab],
            favorites=[_row_to_dict(f) for f in fav],
            server_time=datetime.now(timezone.utc).isoformat(),
        )
