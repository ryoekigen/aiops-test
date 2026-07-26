import json

from fastapi import Depends, FastAPI, HTTPException

from app.auth import require_agent_token
from app.config import Settings, get_settings
from app.inspector import collect_inspection
from app.mimo import MiMoError, chat_with_mimo
from app.schemas import InspectionResponse, RawInspectionResponse

app = FastAPI(
    title="Linux Inspection Agent",
    version="1.0.0",
    description="Collect read-only Linux health data and ask Xiaomi MiMo to analyze it.",
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get(
    "/inspect/raw",
    response_model=RawInspectionResponse,
    dependencies=[Depends(require_agent_token)],
)
async def inspect_raw(
    settings: Settings = Depends(get_settings),
) -> RawInspectionResponse:
    return RawInspectionResponse.model_validate(collect_inspection(settings))


@app.post(
    "/inspect",
    response_model=InspectionResponse,
    dependencies=[Depends(require_agent_token)],
)
async def inspect(
    settings: Settings = Depends(get_settings),
) -> InspectionResponse:
    snapshot = collect_inspection(settings)
    prompt = (
        "请分析下面这台 Linux 服务器的巡检数据。"
        "用中文给出：总体结论、发现的异常、建议操作。"
        "不要虚构数据，不要建议直接执行破坏性命令。\n\n"
        f"{json.dumps(snapshot, ensure_ascii=False)}"
    )
    try:
        analysis = await chat_with_mimo(
            prompt,
            "你是一名谨慎的 Linux SRE，只根据提供的巡检数据分析。",
            settings,
        )
    except MiMoError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return InspectionResponse(
        **snapshot,
        analysis=analysis,
        model=settings.mimo_model,
        model_called=True,
    )
