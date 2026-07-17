"""统计模块 schemas"""
from pydantic import BaseModel


class StatsOut(BaseModel):
    total_read_time: int = 0
    completed_count: int = 0
    streak_days: int = 0
    vocabulary_count: int = 0
