from vk_api.longpoll import CHAT_START_ID, VkEventType, VkLongPoll
from vk_api.utils import get_random_id

from app.core.base_interface.Delivery import EditRequest, SendRequest
from app.core.base_interface.Event import Event, EventType


class VkAdapter:
    def __init__(self, connector):
        self._connector = connector
        self._api = self._connector.get_api()

    def listen(self):
        longpoll = VkLongPoll(self._connector.get_session())
        supported_types = {
            VkEventType.MESSAGE_NEW: EventType.MESSAGE_NEW,
            VkEventType.MESSAGE_EDIT: EventType.MESSAGE_EDIT,
        }
        for event in longpoll.listen():
            event_type = supported_types.get(event.type)
            if event_type is None:
                continue
            yield Event(
                type=event_type,
                text=event.message,
                message_id=event.message_id,
                user_id=getattr(event, "user_id", None),
                chat_id=event.peer_id,
                platform="vk",
                from_me=event.from_me,
            )

    def send(self, request: SendRequest):
        if request.text == "":
            return
        params = {
            "peer_id": request.address.chat_id,
            "message": request.text,
            "random_id": get_random_id(),
        }
        if request.attachments is not None:
            params["attachment"] = request.attachments
        self._api.messages.send(**params)

    @staticmethod
    def is_group_dialog(chat_id: int) -> bool:
        return chat_id > CHAT_START_ID

    def get_attachments(self, message_id: int):
        return self._connector.get_attachments(message_id)

    def edit(self, request: EditRequest):
        params = {
            "peer_id": request.address.chat_id,
            "message_id": request.message_id,
            "message": request.text,
            "dont_parse_links": 1,
        }
        if request.attachments is not None:
            params["attachment"] = request.attachments
        self._api.messages.edit(**params)
