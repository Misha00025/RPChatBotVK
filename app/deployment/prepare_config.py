import argparse

from .configuration import (
    ConfigurationError, ensure_character_bindings_file, ensure_default, load_character_bindings,
    load_configuration, read_token,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", nargs="?", choices=("vk", "tui"), default="vk")
    mode = parser.parse_args().mode
    try:
        ensure_default()
        config = load_configuration()
        if mode == "vk":
            read_token("VK_TOKEN")
        if config["api"] is not None:
            read_token("TDN_PAT")
            ensure_character_bindings_file()
            load_character_bindings()
    except ConfigurationError as error:
        print(error)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
