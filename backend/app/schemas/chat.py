import datetime as dt
from pydantic import BaseModel, ConfigDict, Field


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    role: str
    content: str
    source: str = ""
    created_at: dt.datetime


class ChatReply(BaseModel):
    user: ChatMessageOut
    assistant: ChatMessageOut
    trace: list = []
