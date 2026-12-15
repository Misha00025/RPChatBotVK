import json
import os
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def deployment_directory(path):
    previous = Path.cwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(previous)


class RecordingTransport:
    def __init__(self):
        self.sent_responses = []
        self.edited_responses = []

    def is_group_dialog(self, chat_id):
        return False

    def get_attachments(self, message_id):
        return None

    def send_response(self, response):
        self.sent_responses.append(response)

    def edit_message(self, response):
        self.edited_responses.append(response)

    def listen(self):
        return ()

    def send(self, request):
        pass


class ForwardingRestartTest(unittest.TestCase):
    def test_edit_after_router_restart_targets_the_delivered_copy(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            with deployment_directory(temporary_directory):
                Path("configs").mkdir()
                Path("logs").mkdir()
                Path("configs/config.json").write_text(
                    json.dumps({
                        "log_file": "log.txt",
                        "silence_prefix": "--s",
                        "api": None,
                    }),
                    encoding="utf-8",
                )
                Path("version").write_text("test\n", encoding="utf-8")

                from app.deployment.prepare_state import prepare_state
                from app.core import locations
                from app.core.base_interface.Event import Event, EventType
                from app.core.Router import Router

                prepare_state()
                locations.add_user("same place", 101)
                locations.add_user("same place", 202)

                original = Event(
                    EventType.MESSAGE_NEW, "original text", 3001, 101, 8001, "vk", False
                )
                transport = RecordingTransport()
                first_router = Router(transport, 1, (), "/", "--s", persist_copies=True)
                first_router.route_message(original)
                self.assertEqual(len(transport.sent_responses), 1)

                copy_id = 4002
                copy_peer = 202
                delivered_copy = Event(
                    EventType.MESSAGE_NEW,
                    transport.sent_responses[0].message,
                    copy_id,
                    202,
                    copy_peer,
                    "vk",
                    True,
                )
                first_router.route_message(delivered_copy)

                restarted_transport = RecordingTransport()
                restarted_router = Router(
                    restarted_transport, 1, (), "/", "--s", persist_copies=True
                )
                edited_original = Event(
                    EventType.MESSAGE_EDIT,
                    "updated text",
                    3001,
                    101,
                    8001,
                    "vk",
                    False,
                )
                restarted_router.edit_routed_message(edited_original)

                self.assertEqual(len(restarted_transport.edited_responses), 1)
                edited_copy = restarted_transport.edited_responses[0]
                self.assertEqual(edited_copy.addressee, [(copy_id, copy_peer)])
                self.assertEqual(edited_copy.message, "--redirect--\nОт: 101:\nupdated text")


if __name__ == "__main__":
    unittest.main()
