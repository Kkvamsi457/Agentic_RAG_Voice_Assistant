from pydantic import BaseModel, Field
from typing import List, Optional

class PromptCreate(BaseModel):
    code: str = Field(
        min_length=2,
        max_length=80,
        pattern=r"^[a-zA-Z0-9_-]+$",
    )
    name: str = Field(min_length=2, max_length=160)
    category: str = Field(default="general", max_length=80)
    content: str = Field(min_length=1, max_length=30000)
    is_active: bool = True


class PromptUpdate(BaseModel):
    name: Optional[str] = Field(
        default=None, min_length=2, max_length=160
    )
    category: Optional[str] = Field(default=None, max_length=80)
    content: Optional[str] = Field(
        default=None, min_length=1, max_length=30000
    )
    is_active: Optional[bool] = None


