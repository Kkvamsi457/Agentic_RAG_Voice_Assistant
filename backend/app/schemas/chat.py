from pydantic import BaseModel, Field
from typing import List, Optional

class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    history: List[dict] = Field(default_factory=list)
    selected_tool: Optional[str] = None
    # Existing clients can omit this. The API creates a session automatically.
    session_id: Optional[str] = None
    input_mode: str = "text"
    stt_metadata: Optional[dict] = None


class ChatSessionCreate(BaseModel):
    title: Optional[str] = Field(default=None, max_length=160)


class ChatSessionUpdate(BaseModel):
    title: str = Field(min_length=1, max_length=160)


class RouteRequest(BaseModel):
    message: str
    history: List[dict] = Field(default_factory=list)


class RouteResponse(BaseModel):
    tool: str
    tool_label: str
    reason: str
    input: str


class Citation(BaseModel):
    document: str
    page: int
    section: Optional[str] = None


class ChatResponse(BaseModel):
    answer: str
    tool: str
    tool_label: str
    citations: List[Citation] = Field(default_factory=list)
    steps: List[str] = Field(default_factory=list)
    session_id: Optional[str] = None


