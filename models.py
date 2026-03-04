from pydantic import BaseModel, field_validator
from datetime import datetime
from typing import Optional
import uuid


class Birthday(BaseModel):
    id: str
    full_name: str
    birth_date: str  # Format: YYYY-MM-DD
    chat_id: int
    notify_time: str = "09:00"  # Format: HH:MM
    active: bool = True

    @field_validator('birth_date')
    @classmethod
    def validate_birth_date(cls, v):
        try:
            datetime.strptime(v, '%Y-%m-%d')
            return v
        except ValueError:
            raise ValueError('Birth date must be in YYYY-MM-DD format')

    @field_validator('notify_time')
    @classmethod
    def validate_notify_time(cls, v):
        try:
            datetime.strptime(v, '%H:%M')
            return v
        except ValueError:
            raise ValueError('Notify time must be in HH:MM format')

    @field_validator('id', mode='before')
    @classmethod
    def generate_id_if_empty(cls, v):
        if not v:
            return str(uuid.uuid4())
        return v