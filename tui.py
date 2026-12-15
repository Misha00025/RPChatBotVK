import contextlib
import os
from pathlib import Path
import shutil
import tempfile


def main():
    repository = Path(__file__).resolve().parent
    original_directory = os.getcwd()
    with tempfile.TemporaryDirectory() as sandbox:
        sandbox_path = Path(sandbox)
        (sandbox_path / "configs").mkdir()
        (sandbox_path / "logs").mkdir()
        (sandbox_path / "configs" / "config.ini").write_text(
            "[DEFAULT]\nLogFile=local.log\nSilencePrefix=--s\n", encoding="utf-8")
        shutil.copyfile(repository / "version", sandbox_path / "version")
        os.chdir(sandbox_path)
        try:
            with open("sandbox.log", "w", encoding="utf-8") as output, \
                    contextlib.redirect_stdout(output):
                import curses
                from app import Logger
                from app.Arkadia import Arkadia
                from app.core.Router import Router
                from app.tui_transport import TuiEventSource, TuiSender, TuiState

                def run(screen):
                    state = TuiState()
                    sender = TuiSender(state)
                    source = TuiEventSource(state, screen)
                    router = Router(sender, 1, (), lambda message_id: None, "/", "--s")
                    arkadia = Arkadia(source, router, "/", Logger)
                    arkadia.start()

                curses.wrapper(run)
        finally:
            os.chdir(original_directory)


if __name__ == "__main__":
    main()
