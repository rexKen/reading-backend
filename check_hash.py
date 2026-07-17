"""一次性工具：直接 SQL 灌 20+ 篇文章到 reading.articles。

绕开 mock_data 的静默失败问题。
"""
import re
import textwrap

from dotenv import dotenv_values
from sqlalchemy import create_engine, text

env = dotenv_values(".env")
url = env.get("DATABASE_URL") or "mysql+aiomysql://root:password@localhost:3306/reading"
sync_url = re.sub(r"aiomysql", "pymysql", url)
print("DB:", sync_url)

eng = create_engine(sync_url, future=True)

# 6 个原始模板
SAMPLES = [
    ("How AI Is Reshaping the Software Industry", "tech", "intermediate",
     "# AI in software\n\nArtificial Intelligence is changing how engineers build software."),
    ("The Rise of Remote Work in 2026", "business", "beginner",
     "# Remote work\n\nRemote work is now the default for many knowledge workers."),
    ("A Short History of Coffee Culture", "culture", "beginner",
     "# Coffee\n\nCoffee houses in 17th-century Europe were centers of commerce."),
    ("My Morning Routine", "daily", "beginner",
     "# Morning\n\nI wake up at 7, drink a glass of water, and write three lines."),
    ("Distributed Systems for Beginners", "tech", "advanced",
     "# Distributed systems\n\nA distributed system is a set of computers."),
    ("Reading Every Day Is a Superpower", "daily", "intermediate",
     "# Reading\n\nReading twenty pages a day compounds."),
]

TARGET = 24

with eng.begin() as conn:
    # 清空旧数据
    conn.execute(text("DELETE FROM articles"))
    print("已清空 articles 表")

    # 灌入 TARGET 篇
    for i in range(TARGET):
        base_title, cat, diff, content = SAMPLES[i % len(SAMPLES)]
        seq = i // len(SAMPLES) + 1
        title = f"{base_title} (Part {seq})" if seq > 1 else base_title
        full_content = content + f"\n\nPart {seq} explores this topic further."
        word_count = len(full_content.split())
        conn.execute(
            text(
                "INSERT INTO articles (title, content, category, difficulty, word_count, "
                "is_published, version, created_at, updated_at) "
                "VALUES (:t, :c, :cat, :dif, :wc, 1, 1, NOW(6), NOW(6))"
            ),
            {
                "t": title,
                "c": full_content,
                "cat": cat,
                "dif": diff,
                "wc": word_count,
            },
        )
        print(f"  + {title}")

    n = conn.execute(text("SELECT COUNT(*) FROM articles")).scalar()
    print(f"写入完成。当前 articles 表共 {n} 行。")
