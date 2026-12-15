from app.core.base_interface.Event import Event, EventType
from app.core.base_interface.Transport import PlatformAdapter
from app.core.Router import Router


class Arkadia:

    def __init__(self, adapter: PlatformAdapter, router: Router, cmd_prefix: str, logger):
        self.name = "Аркадия"
        self.adapter = adapter
        self.router = router
        self.cmd_prefix = cmd_prefix
        self.log = logger

    def start(self):
        for event in self.adapter.listen():
            self.handle_event(event)

    def handle_event(self, event: Event):
        if event.type == EventType.MESSAGE_NEW:
            self.check_admin(event)
            self.router.send_response(event)
            self.router.route_message(event)
        elif event.type == EventType.MESSAGE_EDIT:
            self.router.edit_routed_message(event)

    def check_admin(self, event: Event):
        self.log.write_and_print("check admin")
        if not event.from_me:
            return
        from app.core.master_registry import append_masters, remove_masters
        from app.core.CommandParser import CommandParser
        self.log.only_print("check admin from me")
        parser = CommandParser(["admin on", "admin off"], self.cmd_prefix)
        request = event.text
        command_lines: list = parser.find_command_lines(request)
        if len(command_lines) > 1 or len(command_lines) == 0:
            return
        if (command_lines[0] == "admin on"):
            append_masters(event.user_id)
        elif (command_lines[0] == "admin off"):
            remove_masters(event.user_id)

