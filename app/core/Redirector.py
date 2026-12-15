from app.core import alias_management as am
from app.core.base_interface.Event import Event
from app.core.base_interface.Response import Response
from app.core.base_interface.Transport import PlatformAdapter
from app.storage import get_forwarded_copies, save_forwarded_copies


_redirect = "--redirect--"
_service = "--service--"


def _generate_message(event: Event):
    sender_name = "ГМ" if event.from_me else am.get_alias(str(event.user_id))
    return f"{_redirect}\nОт: {sender_name}:\n{event.text}"


class RedirectedMessage:
    def __init__(self, users, text):
        self.users = users
        self.text = text
        self.messages_for_users = []


class Redirector:
    def __init__(self, adapter: PlatformAdapter, persist_copies=False):
        self.adapter = adapter
        self.persist_copies = persist_copies
        self._redirected_messages = {}

    def remember_message(self, event: Event):
        if not event.from_me:
            return
        links = []
        for redirected in self._redirected_messages.values():
            if str(event.user_id) in redirected.users and redirected.text == event.text:
                if self.persist_copies:
                    links.append((
                        redirected.original_key[0], redirected.original_key[1],
                        redirected.original_key[2], event.chat_id, event.message_id,
                        str(event.user_id),
                    ))
                else:
                    redirected.messages_for_users.append((event.message_id, event.user_id))
        if links:
            save_forwarded_copies(links)

    def redirect_message(self, event: Event):
        from app.core import locations
        if self.adapter.is_group_dialog(event.chat_id):
            return
        message_owner = str(event.user_id)
        location = locations.get_user_location(message_owner)
        users = locations.get_users(location)
        if users is None:
            return
        users.remove(message_owner)
        message = _generate_message(event)
        response = Response(message, users)
        response.attachments = self.adapter.get_attachments(event.message_id)
        self._remember_original(event, users, message)
        self.adapter.send_response(response)

    def edit_redirected_messages(self, event: Event):
        if self.persist_copies:
            copies = get_forwarded_copies(event.platform, event.chat_id, event.message_id)
            addressees = [(message_id, chat_id) for chat_id, message_id, _ in copies]
        else:
            redirected = self._redirected_messages.get((event.platform, event.chat_id, event.message_id))
            if redirected is None:
                return
            addressees = redirected.messages_for_users
        if not addressees:
            return
        response = Response(_generate_message(event), addressees)
        response.attachments = self.adapter.get_attachments(event.message_id)
        self.adapter.edit_message(response)

    def send_to_masters(self, event: Event):
        from app.core.master_registry import get_masters
        if self.adapter.is_group_dialog(event.chat_id):
            return
        message_owner = str(event.user_id)
        users = get_masters()
        if message_owner in users:
            users.remove(message_owner)
        message = _generate_message(event)
        response = Response(message, users)
        response.attachments = self.adapter.get_attachments(event.message_id)
        self._remember_original(event, users, message)
        self.adapter.send_response(response)

    def _remember_original(self, event, users, message):
        key = (event.platform, event.chat_id, event.message_id)
        redirected = RedirectedMessage(users, message)
        redirected.original_key = key
        self._redirected_messages[key] = redirected
