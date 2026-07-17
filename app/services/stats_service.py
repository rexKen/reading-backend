"""学习统计服务"""
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.reading_progress import ReadingProgress
from app.models.vocabulary import Vocabulary


class StatsService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def summary(self, user_id: int) -> dict:
        # 累计阅读时长
        total_time_q = select(
            func.coalesce(func.sum(ReadingProgress.total_read_time), 0)
        ).where(ReadingProgress.user_id == user_id)
        total_read_time = (
            await self.session.execute(total_time_q)
        ).scalar_one()

        # 已完成篇数
        done_q = select(func.count(ReadingProgress.id)).where(
            ReadingProgress.user_id == user_id,
            ReadingProgress.is_completed.is_(True),
        )
        completed = (await self.session.execute(done_q)).scalar_one()

        # 词汇量
        vocab_q = select(func.count(Vocabulary.id)).where(
            Vocabulary.user_id == user_id
        )
        vocab_count = (await self.session.execute(vocab_q)).scalar_one()

        # 连续打卡：基于有活动(updated_at 当天)的日期去重往前数
        days_q = (
            select(func.date(ReadingProgress.updated_at))
            .where(
                ReadingProgress.user_id == user_id,
                (ReadingProgress.total_read_time > 0)
                | ReadingProgress.is_completed.is_(True),
            )
            .distinct()
            .order_by(func.date(ReadingProgress.updated_at).desc())
        )
        from datetime import date, timedelta

        days = [
            d.date() if isinstance(d, date) else d
            for d in (await self.session.execute(days_q)).scalars().all()
        ]
        streak = 0
        if days:
            today = date.today()
            cursor = today
            day_set = {d for d in days if isinstance(d, date)}
            while cursor in day_set:
                streak += 1
                cursor -= timedelta(days=1)

        return {
            "total_read_time": int(total_read_time or 0),
            "completed_count": int(completed or 0),
            "streak_days": streak,
            "vocabulary_count": int(vocab_count or 0),
        }
