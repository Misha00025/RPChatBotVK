from app.core.base_interface.Event import Event
from app.core.base_interface.Delivery import MessageAddress, SendRequest
from app.core.base_interface.Transport import PlatformAdapter
from app.core.CommandParser import CommandParser
from app.core.MessageAssembler import MessageAssembler
from app.core.Redirector import Redirector, _redirect, _service


class Router:
    def __init__(self, adapter: PlatformAdapter, group_id, admin_ids,
                 cmd_prefix, silence_prefix, persist_copies=False):
        self.adapter = adapter
        self.group_id = group_id
        self.admin_ids = admin_ids
        self.silence_prefix = silence_prefix
        self.redirector = Redirector(adapter, persist_copies)
        self.assembler = MessageAssembler(cmd_prefix)

    def edit_routed_message(self, event: Event):
        if self.is_redirect(event) or self.is_service(event):
            return
        if not self.is_silence(event):
            self.redirector.edit_redirected_messages(event)

    def route_message(self, event: Event):
        if self.is_redirect(event):
            self.redirector.remember_message(event)
            return
        if self.is_service(event):
            return
        if not self.is_silence(event):
            self.redirector.redirect_message(event)
        else:
            self.redirector.send_to_masters(event)

    def send_response(self, event: Event):
        if self.is_redirect(event) or self.is_service(event):
            return
        message = self.assembler.assembly_message(
            event, self.group_id, event.user_id in self.admin_ids)
        if message == "":
            return
        if self.is_silence(event):
            message = f"{self.silence_prefix}\n{message}"
        self.adapter.send(SendRequest(
            MessageAddress(event.chat_id, event.user_id), message))

    @staticmethod
    def is_redirect(event: Event):
        return len(CommandParser(commands=[""], prefix=_redirect).find_command_lines(event.text)) != 0

    @staticmethod
    def is_service(event: Event):
        return len(CommandParser(commands=[""], prefix=_service).find_command_lines(event.text)) != 0

    def is_silence(self, event: Event):
        return len(CommandParser(commands=[""], prefix=self.silence_prefix).find_command_lines(event.text)) != 0
