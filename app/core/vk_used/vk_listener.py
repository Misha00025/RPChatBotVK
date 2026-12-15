from vk_api.longpoll import VkLongPoll, VkEventType
from app.core.base_interface.Event import Event, EventType


class VkListener:
    def __init__(self, connector):
        self._connector = connector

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
            chat_id = event.chat_id if event.from_chat else None
            yield Event(
                type=event_type,
                text=event.message,
                message_id=event.message_id,
                user_id=getattr(event, "user_id", None),
                chat_id=chat_id,
                from_me=event.from_me,
            )

