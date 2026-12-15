from vk_api.vk_api import VkApi, VkApiMethod
from .vk_group_info import VkGroupInfo


class VkConnector:
    def __init__(self, token):
        self.token = token

    def _init_vk_session(self):
        self._vk_session = VkApi(token=self.token)
        self._vk: VkApiMethod = self._vk_session.get_api()
        self._info = self.get_api().groups.getById(fields=["contacts"])

    def get_info(self) -> VkGroupInfo:
        info = VkGroupInfo(self._info)
        return info

    def get_session(self) -> VkApi:
        return self._vk_session

    def get_api(self) -> VkApiMethod:
        return self._vk

    def get_attachments(self, message_id: int):
        from app.Logger import write_and_print
        full_message = self.get_api().messages.getById(message_ids=message_id)["items"][0]
        attachments = full_message.get("attachments")
        if not attachments:
            return None
        result_attachments = []
        for attachment in attachments:
            attach_type = attachment["type"]
            write_and_print(f"Attach Type: {attach_type}")
            owner_id = attachment[attach_type]["owner_id"]
            media_id = attachment[attach_type]["id"]
            access_key = attachment[attach_type].get("access_key") or ""
            result_attachments.append(
                f"{attach_type}{owner_id}_{media_id}"
                f"{f'_{access_key}' if access_key else ''}")
        return ",".join(result_attachments)

    def connect(self):
        from app.Logger import write_and_print
        try:
            write_and_print("Выполняется подключение к серверам VK")
            self._init_vk_session()
        except Exception as err:
            write_and_print(f"При подключении произошла ошибка: {err}")
            return 1
        finally:
            write_and_print("Подключение прошло успешно!")
            return 0
