from typing import Dict

from pydantic import BaseModel


class TemplateItem(BaseModel):
    key: str
    name: str


class TemplatesResponse(BaseModel):
    templates: Dict[str, TemplateItem]
