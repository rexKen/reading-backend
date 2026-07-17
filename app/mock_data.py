"""Mock 数据：默认账号 + 示例文章。"""
import logging

from sqlalchemy import select

from app.config import get_settings
# 不要直接 import _session_factory（它是 None 占位变量，import 时值固定）
# 改成在函数内 import app.database 访问模块级变量（值会随 init_database 更新）
import app.database as _db
from app.models.article import Article
from app.models.user import User
from app.utils.jwt_utils import hash_password

logger = logging.getLogger(__name__)

# 默认账号（首次启动时自动 seed）
DEFAULT_ADMIN = {
    "username": "admin",
    "password": "admin123",
}

# 12 篇模板，覆盖 4×3 = 12 种 (category × difficulty) 组合
# 其中 6 篇带图（用 picsum 占位图，离线优先会把内容全文下载）
SAMPLE_ARTICLES = [
    {
        "title": "How AI Is Reshaping the Software Industry",
        "category": "tech", "difficulty": "intermediate",
        "image": "https://picsum.photos/seed/ai-software/600/300",
        "content": (
            "# AI in software\n\n"
            "![AI in software](https://picsum.photos/seed/ai-software/600/300)\n\n"
            "Artificial Intelligence is changing how engineers build software. "
            "From code generation to automated testing, AI tools can save time "
            "and reduce bugs.\n\n"
            "## Benefits\n\n- Faster prototyping\n- Smarter tests\n- Better UX\n\n"
            "## Concerns\n\n- IP and licensing\n- Energy costs\n- Trust"
        ),
    },
    {
        "title": "The Rise of Remote Work in 2026",
        "category": "business", "difficulty": "beginner",
        "image": "https://picsum.photos/seed/remote-work/600/300",
        "content": (
            "# Remote work\n\n"
            "![Remote work](https://picsum.photos/seed/remote-work/600/300)\n\n"
            "Remote work is now the default for many knowledge workers. "
            "Companies are figuring out how to keep culture alive with hybrid schedules, "
            "async communication, and digital-first onboarding.\n\n"
            "Tools like Slack, Notion, and Linear have made distributed teams viable "
            "in ways that weren't possible a decade ago."
        ),
    },
    {
        "title": "A Short History of Coffee Culture",
        "category": "culture", "difficulty": "beginner",
        "image": "https://picsum.photos/seed/coffee-history/600/300",
        "content": (
            "# Coffee\n\n"
            "![Coffee culture](https://picsum.photos/seed/coffee-history/600/300)\n\n"
            "Coffee houses in 17th-century Europe were centers of commerce and conversation. "
            "Today, espresso bars shape neighborhoods and social life."
        ),
    },
    {
        "title": "My Morning Routine",
        "category": "daily", "difficulty": "beginner",
        "content": (
            "# Morning\n\n"
            "I wake up at 7, drink a glass of water, and write three lines in a notebook. "
            "Then a 20-minute walk before breakfast.\n\n"
            "Routine is the architecture of freedom."
        ),
    },
    {
        "title": "Distributed Systems for Beginners",
        "category": "tech", "difficulty": "advanced",
        "image": "https://picsum.photos/seed/distributed-systems/600/300",
        "content": (
            "# Distributed systems\n\n"
            "![Consensus](https://picsum.photos/seed/distributed-systems/600/300)\n\n"
            "A distributed system is a set of computers that appears to its users as "
            "one coherent system. Two problems dominate: **consensus** under partial failure, "
            "and **observability**.\n\n"
            "The CAP theorem tells us we can pick at most two of: consistency, availability, "
            "and partition tolerance. In practice, partition tolerance is non-negotiable."
        ),
    },
    {
        "title": "Reading Every Day Is a Superpower",
        "category": "daily", "difficulty": "intermediate",
        "content": (
            "# Reading\n\n"
            "Reading twenty pages a day compounds. After a year, you have read thirty books, "
            "and your vocabulary, focus, and patience all improve."
        ),
    },
    {
        "title": "Quantum Computing: Hype vs Reality",
        "category": "tech", "difficulty": "advanced",
        "image": "https://picsum.photos/seed/quantum/600/300",
        "content": (
            "# Quantum Computing\n\n"
            "![Quantum](https://picsum.photos/seed/quantum/600/300)\n\n"
            "Quantum computers leverage superposition and entanglement. In 2026, "
            "Google's Willow chip (105 qubits) demonstrated below-threshold quantum error "
            "correction, a milestone the field has chased for 30 years.\n\n"
            "## Where it matters\n\n- Cryptography (Shor's algorithm)\n- Quantum chemistry\n"
            "- Optimization (QAOA)\n\nBut for general business workloads, classical silicon "
            "still wins by orders of magnitude."
        ),
    },
    {
        "title": "Why Subscription Models Are Eating Software",
        "category": "business", "difficulty": "intermediate",
        "image": "https://picsum.photos/seed/saas/600/300",
        "content": (
            "# SaaS Economics\n\n"
            "![SaaS](https://picsum.photos/seed/saas/600/300)\n\n"
            "Netflix for cars, Substack for journalism, Notion for office software. "
            "Recurring revenue beats one-time sales for two reasons: predictable cashflow, "
            "and continuous customer relationship.\n\n"
            "The downside? Consumer fatigue is real. The average household pays for 12 "
            "streaming subscriptions."
        ),
    },
    {
        "title": "The Art of Japanese Tea Ceremony",
        "category": "culture", "difficulty": "intermediate",
        "image": "https://picsum.photos/seed/tea-ceremony/600/300",
        "content": (
            "# 茶の湯 (Chanoyu)\n\n"
            "![Tea ceremony](https://picsum.photos/seed/tea-ceremony/600/300)\n\n"
            "The Japanese tea ceremony, developed in the 16th century by Sen no Rikyū, "
            "embodies four principles: **harmony (wa), respect (kei), purity (sei), "
            "and tranquility (jaku)**.\n\n"
            "Every gesture — from folding the napkin to whisking the matcha — is choreographed. "
            "Yet the goal is not perfection; it is presence."
        ),
    },
    {
        "title": "Why Walking Improves Your Thinking",
        "category": "daily", "difficulty": "beginner",
        "content": (
            "# Walking\n\n"
            "A 20-minute walk increases blood flow to the brain by roughly 15%. "
            "Stanford researchers found that walking boosts creative ideation by an average "
            "of 60% compared to sitting.\n\n"
            "The Greeks called it *peripatetic philosophy* — Aristotle taught while walking."
        ),
    },
    {
        "title": "Rust vs Go: When to Use Which",
        "category": "tech", "difficulty": "intermediate",
        "content": (
            "# Rust vs Go\n\n"
            "Both are modern, memory-safe, server-friendly languages — but they optimize "
            "for different things.\n\n"
            "**Go**: fast compile times, simple concurrency (goroutines), excellent tooling. "
            "Best for: services, CLIs, infrastructure.\n\n"
            "**Rust**: zero-cost abstractions, no GC, fine-grained control. "
            "Best for: systems programming, performance-critical paths, WebAssembly.\n\n"
            "Choose Go when developer time matters most. Choose Rust when runtime "
            "performance matters most."
        ),
    },
    {
        "title": "Why Tokyo's Transit System Inspires Cities",
        "category": "culture", "difficulty": "advanced",
        "image": "https://picsum.photos/seed/tokyo-transit/600/300",
        "content": (
            "# Tokyo Transit\n\n"
            "![Tokyo](https://picsum.photos/seed/tokyo-transit/600/300)\n\n"
            "Tokyo's rail network carries 40 million passengers per day with on-time "
            "performance above 99%. Three principles make it work:\n\n"
            "1. **Private operators, public coordination** — JR, Tokyo Metro, Toei share tracks\n"
            "2. **Through-running** — trains cross operator boundaries without transfers\n"
            "3. **Fare integration** — one IC card works across all systems\n\n"
            "The result: a city the size of New York with cleaner air and shorter commutes."
        ),
    },
    {
        "title": "The Rise of Edge Computing",
        "category": "tech", "difficulty": "intermediate",
        "image": "https://picsum.photos/seed/edge-computing/600/300",
        "content": (
            "# Edge Computing\n\n"
            "![Edge](https://picsum.photos/seed/edge-computing/600/300)\n\n"
            "Edge computing pushes computation to the source of data. With 75 billion "
            "IoT devices expected by 2025, centralizing compute in the cloud becomes "
            "infeasible for latency-sensitive workloads."
        ),
    },
    {
        "title": "Why Writing by Hand Still Beats Typing",
        "category": "daily", "difficulty": "beginner",
        "content": (
            "# Handwriting\n\n"
            "Princeton and UCLA studies show students who take notes by hand outperform "
            "those who type, even when typed notes are more verbatim.\n\n"
            "Pen and paper also free the brain from digital distractions."
        ),
    },
    {
        "title": "The Economics of Open Source",
        "category": "business", "difficulty": "advanced",
        "image": "https://picsum.photos/seed/oss/600/300",
        "content": (
            "# Open Source Economics\n\n"
            "![OSS](https://picsum.photos/seed/oss/600/300)\n\n"
            "Open source underpins the modern internet. Three sustainable models:\n\n"
            "1. **Hosted services** (Vercel, GitHub Actions)\n"
            "2. **Support contracts** (Red Hat, MongoDB)\n"
            "3. **Foundation grants** (Linux Foundation, CNCF)"
        ),
    },
    {
        "title": "Iceland's Renewable Energy Miracle",
        "category": "culture", "difficulty": "intermediate",
        "image": "https://picsum.photos/seed/iceland/600/300",
        "content": (
            "# Iceland Energy\n\n"
            "![Iceland](https://picsum.photos/seed/iceland/600/300)\n\n"
            "Iceland generates 100% of its electricity from renewables — 73% hydropower, "
            "27% geothermal. Volcanic geology + glacial rivers = energy independence."
        ),
    },
    {
        "title": "Why You Should Read Fiction",
        "category": "daily", "difficulty": "beginner",
        "content": (
            "# Fiction\n\n"
            "Reading literary fiction increases empathy, measured by the Reading the Mind "
            "in the Eyes test. Fiction is a safe rehearsal of social reality."
        ),
    },
    {
        "title": "How Docker Changed Software Engineering",
        "category": "tech", "difficulty": "intermediate",
        "image": "https://picsum.photos/seed/docker/600/300",
        "content": (
            "# Docker\n\n"
            "![Docker](https://picsum.photos/seed/docker/600/300)\n\n"
            "When Docker launched in 2013, it ended the 'works on my machine' era. "
            "Containers package an app with its dependencies into an isolated unit. "
            "Kubernetes (Google 2014) made them manageable at scale."
        ),
    },
    {
        "title": "Why Open Offices Often Fail",
        "category": "business", "difficulty": "intermediate",
        "content": (
            "# Open Offices\n\n"
            "A Harvard study found face-to-face interaction dropped 70% after a firm moved "
            "to open-plan. People retreat to headphones and Slack to escape interruption.\n\n"
            "Knowledge work needs concentration AND collaboration."
        ),
    },
    {
        "title": "The Lost Art of Letter Writing",
        "category": "culture", "difficulty": "advanced",
        "image": "https://picsum.photos/seed/letters/600/300",
        "content": (
            "# Letters\n\n"
            "![Letters](https://picsum.photos/seed/letters/600/300)\n\n"
            "From Cicero to Van Gogh, the letter has been literature's most intimate form. "
            "It captures thought in its unedited rawness."
        ),
    },
    {
        "title": "Why I Quit Social Media for a Year",
        "category": "daily", "difficulty": "beginner",
        "content": (
            "# Social Media Detox\n\n"
            "After twelve months off Twitter, I read more books in a year than the previous "
            "three combined. I noticed the seasons changing.\n\n"
            "The lesson: I can use it, but I can’t be used by it."
        ),
    },
    {
        "title": "The Future of Personal Computing",
        "category": "tech", "difficulty": "advanced",
        "image": "https://picsum.photos/seed/pc-future/600/300",
        "content": (
            "# Computing Future\n\n"
            "![Computing](https://picsum.photos/seed/pc-future/600/300)\n\n"
            "In 2026, the most consequential shift in personal computing is spatial. The "
            "Apple Vision Pro and Meta Quest 3 are early attempts at the next platform."
        ),
    },
    {
        "title": "The Geography of Innovation",
        "category": "business", "difficulty": "intermediate",
        "image": "https://picsum.photos/seed/innovation/600/300",
        "content": (
            "# Innovation Geography\n\n"
            "![Innovation](https://picsum.photos/seed/innovation/600/300)\n\n"
            "Why Silicon Valley, Bangalore for IT, Shenzhen for hardware? The answer is "
            "proximity. Ideas need collisions, and collisions need coffee shops."
        ),
    },
    {
        "title": "The Art of Reading Slowly",
        "category": "culture", "difficulty": "intermediate",
        "content": (
            "# Slow Reading\n\n"
            "The average book today is abandoned at page 70. Speed-reading promises knowledge "
            "in minutes, but understanding requires friction."
        ),
    },
    {
        "title": "The Engineering Behind ChatGPT",
        "category": "tech", "difficulty": "advanced",
        "image": "https://picsum.photos/seed/llm/600/300",
        "content": (
            "# LLMs\n\n"
            "![LLM](https://picsum.photos/seed/llm/600/300)\n\n"
            "ChatGPT is built on a transformer — the architecture from the 2017 paper "
            "'Attention is All You Need'. GPT-4 training is estimated at $100M+."
        ),
    },
    {
        "title": "The Case for Boring Companies",
        "category": "business", "difficulty": "beginner",
        "content": (
            "# Boring is Profitable\n\n"
            "Berkshire Hathaway has beaten the S&P 500 over 50 years by investing in 'boring' "
            "companies — See’s Candies, GEICO, BNSF Railway.\n\n"
            "In tech: Accenture, ADP, Constellation Software. Boring makes money."
        ),
    },
    {
        "title": "The Jiro Ono Philosophy of Work",
        "category": "culture", "difficulty": "advanced",
        "image": "https://picsum.photos/seed/jiro/600/300",
        "content": (
            "# Jiro Ono\n\n"
            "![Jiro](https://picsum.photos/seed/jiro/600/300)\n\n"
            "Jiro Ono earned three Michelin stars for his 10-seat Sukiyabashi Jiro. He made "
            "the same sushi every day for 75 years. The master is the work."
        ),
    },
    {
        "title": "Walking Meetings",
        "category": "daily", "difficulty": "beginner",
        "content": (
            "# Walking Meetings\n\n"
            "Steve Jobs was famous for walking meetings. So were Charles Darwin and "
            "Aristotle. Companies like GitLab ban seated meetings entirely.\n\n"
            "Walking boosts creative output 60% per Stanford research."
        ),
    },
    {
        "title": "Why Functional Programming Is Eating Software",
        "category": "tech", "difficulty": "advanced",
        "content": (
            "# Functional Programming\n\n"
            "After decades of niche adoption, FP concepts have become mainstream. React "
            "hooks, Rust ownership, Kotlin scope functions — all borrow from FP."
        ),
    },
    {
        "title": "The Lost Library of Alexandria",
        "category": "culture", "difficulty": "beginner",
        "image": "https://picsum.photos/seed/alexandria/600/300",
        "content": (
            "# Alexandria\n\n"
            "![Library](https://picsum.photos/seed/alexandria/600/300)\n\n"
            "The Library of Alexandria held 400,000 scrolls. Euclid wrote the Elements "
            "there. Eratosthenes measured Earth’s circumference.\n\n"
            "Antiquity’s hard drive, irrecoverably corrupted."
        ),
    },
    {
        "title": "How Spotify Scales Engineering",
        "category": "tech", "difficulty": "intermediate",
        "content": (
            "# Spotify Engineering\n\n"
            "Spotify has 1,500+ engineers organized into autonomous squads of 6-12. Each "
            "squad owns a service end-to-end and ships independently.\n\n"
            "The model works because every squad is also a P&L unit — they see the "
            "metrics their decisions affect. Alignment comes from shared goals, not "
            "central planning."
        ),
    },
    {
        "title": "The Power of Naps",
        "category": "daily", "difficulty": "beginner",
        "content": (
            "# Naps\n\n"
            "NASA research found a 26-minute nap improves pilot performance by 34% and "
            "alertness by 100%. The optimal nap is 20 minutes — long enough to reach "
            "stage 2 sleep, short enough to avoid grogginess."
        ),
    },
    {
        "title": "Why Cities Will Always Beat Suburbs",
        "category": "business", "difficulty": "intermediate",
        "content": (
            "# Cities\n\n"
            "After the 2020 remote-work revolution, urban rents are rebounding. Cities "
            "offer the irreplaceable: serendipitous meetings, dense talent pools, and "
            "specialized services.\n\n"
            "A New York block has more economic density than many counties. The suburb "
            "experiment is over."
        ),
    },
    {
        "title": "The Cult of Productivity",
        "category": "culture", "difficulty": "advanced",
        "content": (
            "# Productivity\n\n"
            "The cult of productivity assumes time is the bottleneck. But for most "
            "knowledge work, the bottleneck is attention.\n\n"
            "Cal Newport argues for 'deep work' — long, undistracted sessions on cognitively "
            "demanding tasks. The resistance is not time management but attention management."
        ),
    },
    {
        "title": "The Truth About Multitasking",
        "category": "daily", "difficulty": "beginner",
        "content": (
            "# Multitasking\n\n"
            "Stanford research found multitaskers perform worse on every metric — they’re "
            "slower, more error-prone, and remember less. The brain isn’t designed for "
            "parallel tasks; it rapidly switches between them at high cost.\n\n"
            "The next time you feel busy, ask: am I actually producing?"
        ),
    },
    {
        "title": "The Internet's Missing Middle",
        "category": "business", "difficulty": "advanced",
        "content": (
            "# Internet Middle\n\n"
            "The web was designed to be decentralized. It became centralized anyway — "
            "10 platforms host most of the traffic.\n\n"
            "Protocols like Bluesky, Mastodon, and ATProto attempt to rebuild the missing "
            "middle. The question is whether users care enough to leave the convenience "
            "of centralized feeds."
        ),
    },
    {
        "title": "Why Boredom Is the New Luxury",
        "category": "culture", "difficulty": "intermediate",
        "content": (
            "# Boredom\n\n"
            "In an attention economy, the ability to be bored is a status symbol. "
            "Aggressive monetization of free attention has trained us to never pause.\n\n"
            "Boredom is the soil in which creativity grows. When you’re bored, the mind "
            "wanders — and wandering is where insights come from."
        ),
    },
    {
        "title": "Why Sleep Is the New Productivity Hack",
        "category": "daily", "difficulty": "beginner",
        "content": (
            "# Sleep\n\n"
            "Matthew Walker’s ‘Why We Sleep’ is a landmark: sleep deprivation raises "
            "Alzheimer’s risk, impairs learning, and shortens lifespan. The 8-hour "
            "recommendation is biological, not aspirational.\n\n"
            "Sleep is the highest-leverage health intervention available. Free, too."
        ),
    },
]


async def generate_mock_data() -> None:
    settings = get_settings()
    logger.info(
        f"mock_data start: enable_mock_data={settings.enable_mock_data} "
        f"target_count={settings.mock_article_count}"
    )
    if not settings.enable_mock_data:
        return
    if _db._session_factory is None:
        logger.error("mock_data: _session_factory is None, aborting")
        return
    try:
        await _do_generate(settings)
    except Exception as e:
        logger.error(f"mock_data 异常: {e}", exc_info=True)


async def _do_generate(settings) -> None:
    logger.info("=== _do_generate start ===")
    async with _db._session_factory() as session:
        # 1) Seed 默认 admin 账号：每次启动都强制覆盖 password_hash，
        #    以保证密码哈希方式始终与当前 hash_password() 实现一致。
        # 函数内 from sqlalchemy import 任何名字都会让 select 变 local，
        # 所以这里把用到的名字都显式 import
        from sqlalchemy import delete, func, select, text
        from app.models.vocabulary import Vocabulary
        from app.models.favorite import Favorite
        from app.models.reading_progress import ReadingProgress
        from datetime import datetime, timedelta

        logger.info("step 1: seed admin")
        await session.execute(
            delete(User).where(User.username == DEFAULT_ADMIN["username"])
        )
        # 重置自增 id 让 admin 始终 = 1（vocab/favorite 引用 user_id=1 保持稳定）
        await session.execute(text("ALTER TABLE users AUTO_INCREMENT = 1"))
        admin = User(
            username=DEFAULT_ADMIN["username"],
            password_hash=hash_password(DEFAULT_ADMIN["password"]),
        )
        session.add(admin)
        await session.commit()
        logger.info("step 1 done: admin user inserted")
        logger.info(
            f"已写入默认账号: {DEFAULT_ADMIN['username']} / "
            f"{DEFAULT_ADMIN['password']}"
        )
        # 重新拿一次 admin 拿 id
        admin = (
            await session.execute(
                select(User).where(User.username == DEFAULT_ADMIN["username"])
            )
        ).scalar_one()

        # 2) Seed 示例文章：增量模式（不删旧的）。先查 title 是否存在，不存在才插。
        #    旧数据不会被覆盖，循环到 target_count 倍数。
        logger.info("step 2: seed articles (incremental)")
        import math
        target_count = settings.mock_article_count
        # 拿现有 title 集合（用于查重）
        existing_titles = set(
            (await session.execute(select(Article.title))).scalars().all()
        )
        logger.info(f"  现有 articles 数量：{len(existing_titles)}")
        idx = 0
        added = 0
        while idx < target_count:
            base = SAMPLE_ARTICLES[idx % len(SAMPLE_ARTICLES)]
            seq = idx // len(SAMPLE_ARTICLES) + 1
            title_suffix = f" (Part {seq})" if seq > 1 else ""
            title = f"{base['title']}{title_suffix}"
            # 增量：title 已存在就跳过
            if title in existing_titles:
                idx += 1
                continue
            content_suffix = (
                "\n\nThis is part {seq} of a series exploring '{base_title}'."
            ).format(seq=seq, base_title=base["title"])
            article = Article(
                title=title,
                content=base["content"] + content_suffix,
                category=base["category"],
                difficulty=base["difficulty"],
                word_count=len((base["content"] + content_suffix).split()),
                is_published=True,
                version=1,
            )
            session.add(article)
            existing_titles.add(title)
            added += 1
            idx += 1
        await session.commit()
        logger.info(f"  新增 {added} 篇（已存在的跳过），目标 {target_count} 篇")

        # 统计 category / difficulty 分布
        from sqlalchemy import func as sa_func, select
        cat_count = (await session.execute(
            select(Article.category, sa_func.count(Article.id))
            .group_by(Article.category)
        )).all()
        diff_count = (await session.execute(
            select(Article.difficulty, sa_func.count(Article.id))
            .group_by(Article.difficulty)
        )).all()
        img_count = sum(
            1 for a in (await session.execute(select(Article.content))).all()
            if a[0] and "picsum.photos" in a[0]
        )
        logger.info(
            f"已写入 {target_count} 条 mock 文章（其中 {img_count} 篇带图）"
        )
        for cat, n in cat_count:
            logger.info(f"  category={cat}: {n} 篇")
        for diff, n in diff_count:
            logger.info(f"  difficulty={diff}: {n} 篇")

        # 3) Seed 词汇 / 收藏 / 阅读进度
        # 3a) 30 个生词（来自文章里的关键词汇）
        SAMPLE_VOCAB = [
            ("prototype", "a first working model of a product", "Faster prototyping is a key benefit of modern AI tools.", 1),
            ("hallucination", "AI confidently producing false information", "Trust and hallucination are major concerns.", 1),
            ("hybrid", "combining two or more elements", "Hybrid schedules are common in remote work.", 2),
            ("onboarding", "training new employees", "Digital-first onboarding is becoming the norm.", 2),
            ("espresso", "concentrated coffee beverage", "Espresso bars shape neighborhoods and social life.", 3),
            ("commitment", "a promise to do something", "Discipline is a commitment to consistency.", 4),
            ("superpower", "an extraordinary ability", "Reading is a superpower that compounds over time.", 6),
            ("decentralization", "distributing power away from a center", "Web3 promises decentralization of digital ownership.", 1),
            ("consensus", "general agreement", "Consensus under partial failure is hard.", 5),
            ("observability", "ability to understand system state", "Observability requires good instrumentation.", 5),
            ("superposition", "quantum state of multiple possibilities", "Quantum computers use superposition and entanglement.", 7),
            ("entanglement", "quantum correlation between particles", "Entanglement is the key resource in quantum protocols.", 7),
            ("recurring", "happening repeatedly", "Recurring revenue is the SaaS promise.", 8),
            ("fatigue", "extreme tiredness", "Consumer fatigue is real in subscription markets.", 8),
            ("ceremony", "formal religious or public occasion", "The tea ceremony embodies harmony and respect.", 9),
            ("matcha", "powdered green tea", "Matcha is whisked in a precise motion.", 9),
            ("peripatetic", "traveling from place to place", "Aristotle taught using peripatetic philosophy.", 10),
            ("ideation", "the process of forming ideas", "Walking boosts creative ideation by 60%.", 10),
            ("compounded", "accumulated over time", "Reading twenty pages compounded daily.", 6),
            ("abstractions", "general concepts away from specifics", "Rust offers zero-cost abstractions.", 11),
            ("through-running", "trains crossing operator boundaries", "Through-running reduces transfer friction.", 12),
            ("on-time", "punctual, arriving at the scheduled time", "Tokyo's rail network has 99% on-time performance.", 12),
            ("resilience", "ability to recover quickly", "Distributed systems test for resilience.", 5),
            ("observability", "monitoring system health", "Good observability is critical.", 5),
            ("encryption", "the process of encoding information", "Post-quantum encryption is an active research area.", 7),
            ("throughput", "amount processed per unit time", "Network throughput is bounded by physics.", 1),
            ("latency", "delay before transfer begins", "Latency matters in user-facing services.", 1),
            ("reproducibility", "ability to reproduce results", "Scientific reproducibility is a cornerstone.", 10),
            ("inertia", "tendency to remain unchanged", "Organizational inertia slows change.", 8),
            ("leverage", "use something to maximum advantage", "Engineers leverage abstractions to write less code.", 11),
        ]
        # 3a) 30 个生词（来自文章里的关键词汇）- 增量模式（不删旧的）
        existing_words = set(
            (await session.execute(
                select(Vocabulary.word).where(Vocabulary.user_id == admin.id)
            )).scalars().all()
        )
        vocab_added = 0
        for word, definition, sentence, art_idx in SAMPLE_VOCAB:
            if word in existing_words:
                continue
            vocab = Vocabulary(
                user_id=admin.id,
                word=word,
                definition=definition,
                context_sentence=sentence,
                article_id=art_idx if art_idx <= target_count else None,
                version=1,
            )
            session.add(vocab)
            existing_words.add(word)
            vocab_added += 1
        await session.commit()
        logger.info(f"  生词：新增 {vocab_added}，已存在跳过 {len(SAMPLE_VOCAB) - vocab_added}")

        # 3b) 8 个收藏（增量）
        SAMPLE_FAVS = list(range(1, min(9, target_count + 1)))
        existing_favs = set(
            (await session.execute(
                select(Favorite.article_id).where(Favorite.user_id == admin.id)
            )).scalars().all()
        )
        fav_added = 0
        for art_id in SAMPLE_FAVS:
            if art_id in existing_favs:
                continue
            fav = Favorite(
                user_id=admin.id,
                article_id=art_id,
                version=1,
            )
            session.add(fav)
            fav_added += 1
        await session.commit()
        logger.info(f"  收藏：新增 {fav_added}，已存在跳过 {len(SAMPLE_FAVS) - fav_added}")

        # 3c) 5 篇阅读进度（增量：is_completed 不更新，但其他字段覆盖最新 mock 值）
        for art_id in range(1, 6):
            existing = (await session.execute(
                select(ReadingProgress).where(
                    ReadingProgress.user_id == admin.id,
                    ReadingProgress.article_id == art_id,
                )
            )).scalar_one_or_none()
            if existing is not None:
                # 已存在：跳过，不动用户的真实进度
                continue
            prog = ReadingProgress(
                user_id=admin.id,
                article_id=art_id,
                last_position=art_id * 200,
                completion_rate=20.0 + art_id * 15,
                total_read_time=art_id * 60,
                is_completed=(art_id == 5),
                version=1,
            )
            session.add(prog)
        await session.commit()
        logger.info("已写入 5 条阅读进度（admin）")
