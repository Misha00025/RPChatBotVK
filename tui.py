import contextlib
import os


def main():
    with open(os.devnull, "w") as output, contextlib.redirect_stdout(output):
        import curses
        import config
        from app import Logger
        from app.Arkadia import Arkadia
        from app.core.Router import Router
        from app.tui_transport import TuiAdapter, TuiState

        Logger.initialize()

        def run(screen):
            state = TuiState()
            adapter = TuiAdapter(state, screen)
            router = Router(adapter, 1, (), "/", config.silence_prefix)
            arkadia = Arkadia(adapter, router, "/", Logger)
            arkadia.start()

        curses.wrapper(run)


if __name__ == "__main__":
    main()
