"""Pydantic response/request models."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class ActionItemOut(BaseModel):
    id: int
    task: str
    owner: Optional[str] = None
    deadline: Optional[str] = None

    class Config:
        from_attributes = True


class MeetingOut(BaseModel):
    id: int
    filename: str
    transcript: str
    summary: str
    created_at: datetime
    action_items: list[ActionItemOut] = []

    class Config:
        from_attributes = True


class MeetingListItem(BaseModel):
    id: int
    filename: str
    summary: str
    created_at: datetime

    class Config:
        from_attributes = True
