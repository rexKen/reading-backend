"""生词仓储"""
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.vocabulary import Vocabulary


class VocabularyRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_for_user(self, user_id: int) -> list[Vocabulary]:
        rows = await self.session.execute(
            select(Vocabulary)
            .where(Vocabulary.user_id == user_id)
            .order_by(Vocabulary.created_at.desc())
        )
        return list(rows.scalars().all())

    async def list_updated_since_user(
        self, user_id: int, since
    ) -> list[Vocabulary]:
        q = select(Vocabulary).where(Vocabulary.user_id == user_id)
        if since is not None:
            q = q.where(Vocabulary.updated_at > since)
        rows = await self.session.execute(q)
        return list(rows.scalars().all())

    async def get_by_id(self, vocab_id: int) -> Optional[Vocabulary]:
        result = await self.session.execute(
            select(Vocabulary).where(Vocabulary.id == vocab_id)
        )
        return result.scalar_one_or_none()

    async def find_by_word(
        self, user_id: int, word: str
    ) -> Optional[Vocabulary]:
        result = await self.session.execute(
            select(Vocabulary).where(
                Vocabulary.user_id == user_id, Vocabulary.word == word
            )
        )
        return result.scalar_one_or_none()

    async def upsert(
        self, user_id: int, payload: dict, client_version: int
    ) -> tuple[Vocabulary, bool]:
        server_id = payload.get("id")
        if server_id:
            existing = await self.get_by_id(int(server_id))
            if existing:
                if client_version >= existing.version:
                    for k, v in payload.items():
                        if k in ("id", "created_at"):
                            continue
                        if hasattr(existing, k):
                            setattr(existing, k, v)
                    existing.version = max(existing.version, client_version) + 1
                    await self.session.flush()
                    await self.session.refresh(existing)
                    return existing, True
                return existing, False

        # 按 word 判重（同一用户下唯一）
        word = payload.get("word", "")
        if not word:
            raise ValueError("word 必填")
        dup = await self.find_by_word(user_id, word)
        if dup:
            dup.definition = payload.get("definition", dup.definition)
            dup.context_sentence = payload.get(
                "context_sentence", dup.context_sentence
            )
            dup.article_id = payload.get("article_id", dup.article_id)
            dup.version = max(dup.version, client_version) + 1
            await self.session.flush()
            await self.session.refresh(dup)
            return dup, True

        row = Vocabulary(
            user_id=user_id,
            word=word,
            definition=payload.get("definition"),
            context_sentence=payload.get("context_sentence"),
            article_id=payload.get("article_id"),
            version=client_version + 1,
        )
        self.session.add(row)
        await self.session.flush()
        await self.session.refresh(row)
        return row, True

    async def delete(self, vocab: Vocabulary) -> None:
        await self.session.delete(vocab)
        await self.session.flush()
