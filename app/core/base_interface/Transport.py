from typing import Iterable, Protocol

from app.core.base_interface.Event import Event
from app.core.base_interface.Response import Response


class EventSource(Protocol):
    def listen(self) -> Iterable[Event]: ...


class MessageSender(Protocol):
    def send_response(self, response: Response) -> None: ...

    def edit_message(self, response: Response) -> None: ...
