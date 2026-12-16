from dataclasses import dataclass


@dataclass(frozen=True)
class MessageAddress:
    chat_id: int
    user_id: int | None


@dataclass(frozen=True)
class SendRequest:
    address: MessageAddress
    text: str
    attachments: str | None = None


@dataclass(frozen=True)
class EditRequest:
    address: MessageAddress
    message_id: int
    text: str
    attachments: str | None = None
