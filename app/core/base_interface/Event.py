from dataclasses import dataclass
from enum import Enum


class EventType(str, Enum):
    MESSAGE_NEW = "message_new"
    MESSAGE_EDIT = "message_edit"


@dataclass(frozen=True)
class Event:
    type: EventType
    text: str
    message_id: int
    user_id: int | None
    chat_id: int | None = None
    from_me: bool = False
