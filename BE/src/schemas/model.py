from pydantic import BaseModel


class ModelFigureItem(BaseModel):
    id: str
    title: str
    filename: str
    url: str
    available: bool
    updated_at: str | None = None


class ModelEvalFiguresResponse(BaseModel):
    dataset: str
    figures: list[ModelFigureItem]
    tool: str = "matplotlib"


class ModelRegenerateResponse(BaseModel):
    success: bool
    message: str
