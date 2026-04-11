import asyncio
from sqlalchemy import select

from app.database import async_session, init_db
from app.models.models import Company


DATA_SOURCES = [
    {"name": "天眼查", "source": "tianyancha", "type": "business"},
    {"name": "企查查", "source": "qichacha", "type": "business"},
    {"name": "百度新闻", "source": "baidu_news", "type": "news"},
    {"name": "搜狗新闻", "source": "sogou_news", "type": "news"},
    {"name": "Boss直聘", "source": "zhipin", "type": "job"},
    {"name": "拉勾网", "source": "lagou", "type": "job"},
    {"name": "看准网", "source": "kanzhun", "type": "review"},
    {"name": "脉脉", "source": "maimai", "type": "review"},
]


async def seed():
    await init_db()

    async with async_session() as session:
        result = await session.execute(select(Company).limit(1))
        if result.scalar():
            print("Database already has data, skipping seed.")
            return

    print("Seed data completed. Data source registry is configured in code.")


if __name__ == "__main__":
    asyncio.run(seed())
