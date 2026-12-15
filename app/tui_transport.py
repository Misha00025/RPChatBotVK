from collections import deque
from dataclasses import dataclass
import curses
import textwrap

from app.core.base_interface.Event import Event, EventType
from app.core.base_interface.Delivery import SendRequest
from app.core.base_interface.Response import Response


@dataclass
class Message:
    message_id: int
    owner_id: int | None
    chat_id: int | None
    direction: str
    destination: str
    text: str
    is_original: bool = False


class TuiState:
    def __init__(self):
        self.next_message_id = 1
        self.histories = {101: [], 102: []}
        self.chat_histories = {}
        self.events = deque()

    def _allocate_id(self):
        message_id = self.next_message_id
        self.next_message_id += 1
        return message_id

    def add_user_message(self, user_id: int, text: str):
        message_id = self._allocate_id()
        self.histories[user_id].append(
            Message(message_id, user_id, None, "YOU", "bot", text, True))
        return Event(
            type=EventType.MESSAGE_NEW, text=text, message_id=message_id,
            user_id=user_id, chat_id=user_id, platform="tui", from_me=False)

    def add_outgoing_message(self, user_id: int, text: str):
        message_id = self._allocate_id()
        self.histories[user_id].append(
            Message(message_id, user_id, None, "BOT", str(user_id), text))
        self.events.append(Event(
            type=EventType.MESSAGE_NEW, text=text, message_id=message_id,
            user_id=user_id, chat_id=user_id, platform="tui", from_me=True))

    def add_chat_message(self, chat_id: int, text: str):
        message_id = self._allocate_id()
        self.chat_histories.setdefault(chat_id, []).append(
            Message(message_id, None, chat_id, "BOT", f"chat {chat_id}", text))
        self.events.append(Event(
            type=EventType.MESSAGE_NEW, text=text, message_id=message_id,
            user_id=None, chat_id=chat_id, platform="tui", from_me=True))

    def edit_copy(self, user_id: int, message_id: int, text: str):
        for message in self.histories.get(user_id, ()):
            if message.message_id == message_id and message.owner_id == user_id:
                message.text = text
                return


class TuiAdapter:
    def __init__(self, state: TuiState, screen):
        self.state = state
        self.ui = TuiScreen(state, screen)

    def listen(self):
        while not self.ui.exiting:
            while self.state.events:
                event = self.state.events.popleft()
                if event.from_me and event.user_id in self.ui.selected:
                    self.ui.selected[event.user_id] = (
                        len(self.state.histories[event.user_id]) - 1)
                yield event
            self.ui.read_action()

    def send(self, request: SendRequest):
        if request.address.chat_id in self.state.histories:
            self.state.add_outgoing_message(
                request.address.chat_id, request.text)
        else:
            self.state.add_chat_message(request.address.chat_id, request.text)

    def is_group_dialog(self, chat_id: int) -> bool:
        return chat_id not in self.state.histories

    def get_attachments(self, message_id: int):
        return None

    def send_response(self, response: Response) -> None:
        if response.is_chat_response:
            self.state.add_chat_message(int(response.addressee[0]), response.message)
            return
        for recipient in response.addressee:
            self.state.add_outgoing_message(int(recipient), response.message)

    def edit_message(self, response: Response) -> None:
        for message_id, recipient in response.addressee:
            self.state.edit_copy(int(recipient), int(message_id), response.message)


class TuiScreen:
    USERS = (101, 102)

    def __init__(self, state: TuiState, screen):
        self.state = state
        self.screen = screen
        self.user_index = 0
        self.focus = 2
        self.selected = {101: -1, 102: -1}
        self.composer = ""
        self.cursor = 0
        self.editing_id = None
        self.exiting = False
        try:
            curses.curs_set(1)
        except curses.error:
            pass

    @property
    def user_id(self):
        return self.USERS[self.user_index]

    def read_action(self):
        self.draw()
        try:
            key = self.screen.get_wch()
        except curses.error:
            return
        self.handle_key(key)

    def handle_key(self, key):
        if key == curses.KEY_F10:
            self.exiting = True
            return
        if key == "\t":
            self.focus = (self.focus + 1) % 3
            return
        if key == "\x1b":
            if self.editing_id is not None:
                self.editing_id = None
                self.composer = ""
                self.cursor = 0
            return
        if key == curses.KEY_F2:
            self.start_edit()
            return
        if key in (curses.KEY_UP, curses.KEY_LEFT):
            self.move(-1)
            return
        if key in (curses.KEY_DOWN, curses.KEY_RIGHT):
            self.move(1)
            return
        if key in ("\n", "\r", curses.KEY_ENTER):
            if self.focus == 2:
                self.submit()
            return
        if self.focus != 2:
            return
        if key in (curses.KEY_BACKSPACE, "\b", "\x7f"):
            if self.cursor:
                self.composer = self.composer[:self.cursor - 1] + self.composer[self.cursor:]
                self.cursor -= 1
        elif isinstance(key, int):
            if key == curses.KEY_DC and self.cursor < len(self.composer):
                self.composer = self.composer[:self.cursor] + self.composer[self.cursor + 1:]
            elif key == curses.KEY_HOME:
                self.cursor = 0
            elif key == curses.KEY_END:
                self.cursor = len(self.composer)
        elif isinstance(key, str) and len(key) == 1 and key.isprintable():
            self.composer = self.composer[:self.cursor] + key + self.composer[self.cursor:]
            self.cursor += 1

    def move(self, direction):
        if self.focus == 0:
            new_index = (self.user_index + direction) % len(self.USERS)
            if new_index != self.user_index:
                self.user_index = new_index
                if self.editing_id is not None:
                    self.editing_id = None
                    self.composer = ""
                    self.cursor = 0
        elif self.focus == 1:
            messages = self.state.histories[self.user_id]
            if not messages:
                self.selected[self.user_id] = -1
            else:
                index = self.selected[self.user_id]
                if index < 0:
                    index = len(messages) - 1
                self.selected[self.user_id] = max(0, min(len(messages) - 1, index + direction))
        elif direction < 0 and self.cursor:
            self.cursor -= 1
        elif direction > 0 and self.cursor < len(self.composer):
            self.cursor += 1

    def start_edit(self):
        messages = self.state.histories[self.user_id]
        index = self.selected[self.user_id]
        if index < 0 and messages:
            index = len(messages) - 1
        if not 0 <= index < len(messages):
            return
        message = messages[index]
        if not message.is_original or message.owner_id != self.user_id:
            return
        self.editing_id = message.message_id
        self.composer = message.text
        self.cursor = len(self.composer)
        self.focus = 2

    def submit(self):
        if not self.composer:
            return
        text = self.composer
        if self.editing_id is None:
            event = self.state.add_user_message(self.user_id, text)
            self.state.events.append(event)
            self.selected[self.user_id] = len(self.state.histories[self.user_id]) - 1
        else:
            message_id = self.editing_id
            for message in self.state.histories[self.user_id]:
                if message.message_id == message_id and message.is_original:
                    message.text = text
                    break
            self.state.events.append(Event(
                type=EventType.MESSAGE_EDIT, text=text, message_id=message_id,
                user_id=self.user_id, chat_id=self.user_id, platform="tui",
                from_me=False))
            self.editing_id = None
        self.composer = ""
        self.cursor = 0

    def _message_lines(self, message, width):
        header = f"{message.direction} #{message.message_id} -> {message.destination}"
        lines = [header]
        for paragraph in message.text.splitlines() or [""]:
            lines.extend(textwrap.wrap(
                paragraph, max(1, width - 2), replace_whitespace=False,
                drop_whitespace=True) or [""])
        return lines

    def _add(self, row, text, width, attr=0):
        if width <= 1:
            return
        try:
            self.screen.addnstr(row, 0, text, width - 1, attr)
        except curses.error:
            pass

    def draw(self):
        self.screen.erase()
        height, width = self.screen.getmaxyx()
        if height <= 0 or width <= 0:
            return
        if height < 6 or width < 16:
            self._add(0, "Resize terminal for chat", width)
            self.screen.refresh()
            return

        selectors = "  ".join(
            f"{'>' if index == self.user_index else ' '}User {user_id}"
            for index, user_id in enumerate(self.USERS))
        self._add(0, selectors, width, curses.A_REVERSE if self.focus == 0 else 0)
        self._add(1, f"Focus: {('users', 'history', 'composer')[self.focus]}", width)

        messages = self.state.histories[self.user_id]
        if messages and self.selected[self.user_id] < 0:
            self.selected[self.user_id] = len(messages) - 1
        selected = self.selected[self.user_id]
        rendered = []
        bounds = []
        for index, message in enumerate(messages):
            start = len(rendered)
            rendered.extend(self._message_lines(message, width))
            bounds.append((start, len(rendered), index == selected))
            rendered.append("")
        history_height = height - 5
        scroll = max(0, len(rendered) - history_height)
        if 0 <= selected < len(bounds):
            start, end, _ = bounds[selected]
            if start < scroll:
                scroll = start
            elif end > scroll + history_height:
                scroll = end - history_height
        for row, line_index in enumerate(range(scroll, min(len(rendered), scroll + history_height)), 2):
            is_selected = any(start <= line_index < end and selected_row
                              for start, end, selected_row in bounds)
            self._add(row, rendered[line_index], width,
                      curses.A_REVERSE if is_selected and self.focus == 1 else 0)

        composer_y = height - 3
        prefix = "Edit: " if self.editing_id is not None else "Say: "
        composer_width = max(0, width - len(prefix) - 1)
        composer_start = max(0, self.cursor - composer_width + 1)
        visible_composer = self.composer[composer_start:composer_start + composer_width]
        self._add(composer_y, prefix + visible_composer, width,
                  curses.A_REVERSE if self.focus == 2 else 0)
        status = f"User {self.user_id} | {len(messages)} messages"
        self._add(height - 2, status, width)
        self._add(height - 1, "Tab focus  Arrows navigate  Enter send/save  F2 edit  Esc cancel  F10 quit",
                  width)
        if self.focus == 2:
            try:
                self.screen.move(
                    composer_y,
                    min(width - 1, len(prefix) + self.cursor - composer_start))
            except curses.error:
                pass
        self.screen.refresh()
