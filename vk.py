from time import sleep

import config
from app import Logger
from app.Arkadia import Arkadia
from app.core.Router import Router
from app.core.vk_used.vk_connector import VkConnector
from app.core.vk_used.vk_listener import VkListener
from app.core.vk_used.vk_sender import VkSender


def _start():
    Logger.initialize(truncate=True)
    Logger.write_datetime_in_console()
    Logger.write_and_print(
        f'Инициализация модуля "Аркадия" версии {config.version} завершена!')

    if config.api is not None:
        from app.tdn import check_connect
        connected = False
        while not connected:
            try:
                connected, response = check_connect()
                if not connected:
                    raise Exception(f"Can not connect to server: {response}")
            except Exception as error:
                Logger.write_and_print(error)
                sleep(1)
    else:
        print("Bot is running without connection to server")

    arkadia = None
    while True:
        try:
            if arkadia is None:
                connector = VkConnector(config.load_vk_token())
                connector.connect()
                info = connector.get_info()
                source = VkListener(connector)
                sender = VkSender(connector)
                router = Router(sender, info.id, info.admin_ids,
                                connector.get_attachments, "/", config.silence_prefix)
                arkadia = Arkadia(source, router, "/", Logger)
            arkadia.start()
        except KeyboardInterrupt:
            Logger.write_and_print("Выполнено принудительное отключение бота")
            Logger.save_logs()
            break
        except Exception as error:
            Logger.only_print("Произошла непредвиденная ошибка! Проверьте логи!")
            Logger.only_write(f"{error.with_traceback(error.__traceback__)}")
        finally:
            Logger.save_logs()


if __name__ == "__main__":
    _start()
