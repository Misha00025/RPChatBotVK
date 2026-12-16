import json
import re
import sys
import tempfile
from pathlib import Path
import unittest
from types import SimpleNamespace
from unittest.mock import patch


class TdnRollTest(unittest.TestCase):
    def test_bound_user_rolls_dice_with_computed_virtual_field(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            bindings_path = Path(temporary_directory) / "characters.json"
            bindings_path.write_text(
                json.dumps({
                    "vk": {"101": "123e4567-e89b-12d3-a456-426614174000"},
                    "tui": {"101": "123e4567-e89b-12d3-a456-426614174001"},
                }),
                encoding="utf-8",
            )
            from app.deployment.configuration import load_character_bindings

            character_bindings = load_character_bindings(bindings_path)

        config = SimpleNamespace(
            log_file_name="test.log",
            api=SimpleNamespace(
                protocol="https",
                host="gateway.example",
                port=None,
                verify=True,
                campaign_id=42,
            ),
            tdn_pat="test-pat",
            character_bindings=character_bindings,
        )
        with patch.dict(sys.modules, {"config": config}):
            from app.modules.DiceModule.DicesAPI import DicesAPI
            from app.core.MessageAssembler import MessageAssembler
            from app.core.base_interface.Event import Event, EventType

            response = SimpleNamespace(
                status_code=200,
                json=lambda: {
                    "baseFields": [],
                    "virtualFields": [
                        {"key": "total", "value": 12.5, "diagnostic": None}
                    ],
                },
            )
            with (
                patch("app.tdn.requests.get", return_value=response) as get,
                patch.object(sys.modules[DicesAPI.__module__].log, "write_and_print"),
            ):
                result = MessageAssembler(cmd_prefix="/").assembly_message(
                    Event(
                        type=EventType.MESSAGE_NEW,
                        text="/d1+:total:",
                        message_id=1,
                        user_id=101,
                        chat_id=101,
                        platform="tui",
                        from_me=False,
                    ),
                    group_id=1,
                )

            self.assertEqual(
                float(re.search(r": ([0-9]+(?:\.[0-9]+)?) \(", result).group(1)),
                13.5,
            )
            get.assert_called_once()
            self.assertEqual(
                get.call_args.args[0],
                "https://gateway.example/api/campaigns/42/characters/123e4567-e89b-12d3-a456-426614174001/computed-sheet",
            )


if __name__ == "__main__":
    unittest.main()
