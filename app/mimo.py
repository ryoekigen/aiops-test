import httpx

from app.config import Settings


class MiMoError(RuntimeError):
    pass


async def chat_with_mimo(
    message: str,
    system_prompt: str,
    settings: Settings,
) -> str:
    url = f"{settings.mimo_base_url.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.mimo_api_key.get_secret_value()}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.mimo_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": message},
        ],
    }

    try:
        async with httpx.AsyncClient(timeout=settings.mimo_timeout_seconds) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        detail = exc.response.text[:500]
        raise MiMoError(
            f"MiMo API 返回 HTTP {exc.response.status_code}: {detail}"
        ) from exc
    except httpx.HTTPError as exc:
        raise MiMoError(f"无法连接 MiMo API: {exc}") from exc

    data = response.json()
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise MiMoError("MiMo API 返回了无法识别的响应格式") from exc

    if not isinstance(content, str):
        raise MiMoError("MiMo API 响应中缺少文本内容")
    return content
