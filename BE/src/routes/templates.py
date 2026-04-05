from fastapi import APIRouter

from src.schemas.template import TemplateItem, TemplatesResponse
from src.services.template_service import list_templates

router = APIRouter(tags=["templates"])


@router.get("/templates", response_model=TemplatesResponse)
def get_templates() -> TemplatesResponse:
    templates = list_templates()
    result = {
        key: TemplateItem(key=key, name=item["name"])
        for key, item in templates.items()
    }
    return TemplatesResponse(templates=result)
