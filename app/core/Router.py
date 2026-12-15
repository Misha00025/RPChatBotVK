from app.core.base_interface.Event import Event
from app.core.base_interface.Response import Response
from app.core.base_interface.Transport import MessageSender
from app.core.CommandParser import CommandParser
from app.core.MessageAssembler import MessageAssembler
from app.core.Redirector import Redirector, _redirect, _service


class Router:
    def __init__(self, sender: MessageSender, group_id, admin_ids, get_attachments,
                 cmd_prefix, silence_prefix):
        self.sender = sender
        self.group_id = group_id
        self.admin_ids = admin_ids
        self.silence_prefix = silence_prefix
        self.redirector = Redirector(sender, get_attachments)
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
        response = self.make_response(event)
        message = response.message
        if message == "":
            return
        if self.is_silence(event):
            message = f"{self.silence_prefix}\n{message}"
        response.message = message
        self.sender.send_response(response)

    def make_response(self, event: Event):
        message = self.assembler.assembly_message(
            event, self.group_id, event.user_id in self.admin_ids)
        response = Response(message, [event.user_id])
        if event.chat_id is not None:
            response.set_chat_id(event.chat_id)
        return response

    @staticmethod
    def is_redirect(event: Event):
        return len(CommandParser(commands=[""], prefix=_redirect).find_command_lines(event.text)) != 0

    @staticmethod
    def is_service(event: Event):
        return len(CommandParser(commands=[""], prefix=_service).find_command_lines(event.text)) != 0

    def is_silence(self, event: Event):
        return len(CommandParser(commands=[""], prefix=self.silence_prefix).find_command_lines(event.text)) != 0
