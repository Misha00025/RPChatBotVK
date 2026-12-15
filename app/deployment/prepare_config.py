import argparse

from .configuration import ConfigurationError, ensure_default, load_configuration, read_token


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", nargs="?", choices=("vk", "tui"), default="vk")
    mode = parser.parse_args().mode
    try:
        ensure_default()
        config = load_configuration()
        if mode == "vk":
            if config["vk"] is None:
                raise ConfigurationError(f'{config["path"]}: missing required vk.token_file')
            read_token(config["path"], config["vk"]["token_file"], "vk.token_file")
        api = config["api"]
        if api is not None:
            read_token(config["path"], api["service_token_file"], "api.service_token_file", strip=True)
    except ConfigurationError as error:
        print(error)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
