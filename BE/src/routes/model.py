import asyncio
import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from src.config.settings import settings
from src.schemas.model import ModelEvalFiguresResponse, ModelFigureItem, ModelRegenerateResponse
from src.services import model_eval_service

router = APIRouter(tags=["model"])
logger = logging.getLogger(__name__)


@router.get("/model/eval-figures", response_model=ModelEvalFiguresResponse)
def get_eval_figures() -> ModelEvalFiguresResponse:
    prefix = settings.api_prefix.rstrip("/")
    figures = [
        ModelFigureItem(**item)
        for item in model_eval_service.list_figure_metadata(api_prefix=prefix)
    ]
    return ModelEvalFiguresResponse(
        dataset=model_eval_service.default_dataset_name(),
        figures=figures,
        tool="matplotlib",
    )


@router.get("/model/figures/{filename}")
def get_figure_file(filename: str) -> FileResponse:
    path = model_eval_service.resolve_figure_path(filename)
    if path is None:
        raise HTTPException(status_code=404, detail="Figure not found.")
    return FileResponse(path, media_type="image/png", filename=filename)


@router.post("/model/regenerate-figures", response_model=ModelRegenerateResponse)
async def regenerate_figures() -> ModelRegenerateResponse:
    ok, message = await asyncio.to_thread(model_eval_service.regenerate_figures)
    if not ok:
        logger.warning("Model figure regeneration failed: %s", message)
        raise HTTPException(status_code=500, detail=message)
    return ModelRegenerateResponse(success=True, message=message)
