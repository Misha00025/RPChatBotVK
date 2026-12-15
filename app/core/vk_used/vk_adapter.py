from vk_api.longpoll import CHAT_START_ID, VkEventType, VkLongPoll
from vk_api.utils import get_random_id

from app.core.base_interface.Delivery import SendRequest
from app.core.base_interface.Event import Event, EventType
from app.core.base_interface.Response import Response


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

    def send_response(self, response: Response):
        addressees, message, attachments = response.addressee, response.message, response.attachments
        if response.is_chat_response:
            self._write_msg_to_chat(addressees[0], message)
        else:
            for addressee in addressees:
                self._write_msg(addressee, message, attachments)

    def edit_message(self, response: Response):
        # print("Edit messages in vk")
        addressees, message, attachments = response.addressee, response.message,response.attachments
        for addressee in addressees:
            message_id, user_id = addressee
            self._edit_message(user_id, message_id, message, attachments)

    def _edit_message(self, peer_id, message_id, new_message, attachments = None):
        if attachments is not None:
            self._api.messages.edit(
                peer_id=peer_id,
                message_id=message_id,
                message=new_message,
                attachment = attachments,
                dont_parse_links=1
            )
        else:
            self._api.messages.edit(
                peer_id=peer_id,
                message_id=message_id,
                message=new_message,
                dont_parse_links=1
            )

    def _write_msg(self, user_id, message, attachment = None):
        if message == "":
            return
        if attachment is not None:
            self._api.messages.send(
                user_id=user_id,
                message=message,
                random_id=get_random_id(),
                attachment = attachment
            )
        else:
            self._api.messages.send(
                user_id=user_id,
                message=message,
                random_id=get_random_id()
            )

    def _write_msg_to_chat(self, chat_id, message, attachment = None):
        if message == "":
            return
        if attachment is not None:
            self._api.messages.send(
                chat_id=chat_id,
                message=message,
                random_id=get_random_id(),
                attachment = attachment
            )
        else:
                self._api.messages.send(
                chat_id=chat_id,
                message=message,
                random_id=get_random_id(),
            )
