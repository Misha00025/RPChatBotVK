

class User:

    def __init__(self, user_id, group_id, is_admin=False, *, platform: str | None = None):
        self.group_id = group_id
        self._user_id = user_id
        self._is_admin = is_admin
        self._platform = platform

    def get_user_id(self):
        return self._user_id

    def get_platform(self):
        return self._platform

    def is_admin(self):
        return self._is_admin

    def exist(self):
        return self.user is not None
