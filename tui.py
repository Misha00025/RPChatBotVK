import contextlib
import os


def main():
    with open(os.devnull, "w") as output, contextlib.redirect_stdout(output):
        import curses
        import config
        from app import Logger
        from app.Arkadia import Arkadia
        from app.core.Router import Router
        from app.tui_transport import TuiEventSource, TuiSender, TuiState

        Logger.initialize()

        def run(screen):
            state = TuiState()
            sender = TuiSender(state)
            source = TuiEventSource(state, screen)
            router = Router(sender, 1, (), lambda message_id: None, "/", config.silence_prefix)
            arkadia = Arkadia(source, router, "/", Logger)
            arkadia.start()

        curses.wrapper(run)


if __name__ == "__main__":
    main()
