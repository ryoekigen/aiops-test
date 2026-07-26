import secrets

from fastapi import Depends, Header, HTTPException, status

from app.config import Settings, get_settings


def require_agent_token(
    x_agent_token: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> None:
    expected = settings.agent_api_token.get_secret_value()
    if x_agent_token is None or not secrets.compare_digest(x_agent_token, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Agent-Token",
        )
