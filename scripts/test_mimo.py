import asyncio

from app.config import get_settings
from app.mimo import chat_with_mimo


async def main() -> None:
    settings = get_settings()
    answer = await chat_with_mimo(
        "请只回复：小米模型调用成功",
        "严格按照用户要求简短回复。",
        settings,
    )
    print(f"model: {settings.mimo_model}")
    print(f"response: {answer}")


if __name__ == "__main__":
    asyncio.run(main())
