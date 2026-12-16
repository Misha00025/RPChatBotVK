import re
import math

from app.core.User import User
from .DiceController import DiceController, redecorate
from app.modules.BaseModule.BaseAPI import BaseAPI
from app.core.CommandParser import CommandParser
from app import Logger as log


_math_symbols = ["+", "-", "/", "*", "(", ")"]
_symbols = ["(", ")"]


def parse_parameters(cp: CommandParser, line: str) -> tuple[str, str]:
    parameters = line
    next_line = ""
    return (parameters, next_line)




def parse_line_on_command(cp: CommandParser, line) -> tuple[str, str, str]:
    result = None
    command = cp.find_command_in_line(line)
    if command is None:
        return result
    
    prefix = cp.find_prefix_in_line(line, command)
    parameters = cp.find_parameters_in_line(line, command)

    return prefix, command, parameters


def parse_line_on_sublines(line: str) -> list[str]:
    result = [line]
    for a in _math_symbols:
        parts = []
        for part in result:
            parts.extend(part.split(a))
        result = parts
    return result


def replace(source_line: str, old_and_new_list: list) -> str:
    result = ""
    if len(old_and_new_list) == 0:
        return source_line
    if source_line == "":
        return ""
    subline = old_and_new_list[0][0]
    result_subline = old_and_new_list[0][1]
    old_and_new_list.remove(old_and_new_list[0])
    index = source_line.find(subline)
    new_line = source_line[0 : index + len(subline)]
    new_line = new_line.replace(subline, result_subline)
    if subline != source_line:
        next_line = source_line[index + len(subline): ]
        new_line += replace(next_line, old_and_new_list)
    log.write_and_print((new_line, old_and_new_list))
    result = new_line
    return result


def apply_modifier(char_value):
    """Применяет формулу"""
    return math.floor((char_value - 10) / 2)


def _resolve_field(sheet, key):
    matches = [("base", field) for field in sheet["baseFields"] if field["key"] == key]
    matches.extend(("virtual", field) for field in sheet["virtualFields"] if field["key"] == key)
    if not matches:
        return "missing", None
    if len(matches) != 1:
        return "ambiguous", None
    kind, field = matches[0]
    if kind == "base":
        value = field.get("effectiveValue")
    elif "diagnostic" in field and field["diagnostic"] is None:
        value = field.get("value")
    else:
        return "non_numeric", None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return "non_numeric", None
    if isinstance(value, float) and not math.isfinite(value):
        return "non_numeric", None
    return None, value


class DicesAPI(BaseAPI):

    def __init__(self):
        self.commands = ["dice ", "d", "куб ", "к"]
        super().__init__(self.commands)
        self.dice_controller = DiceController()

    def assembly_message(self, user, command_lines: list[str], request) -> str:
        import numexpr as ne
        import config
        from app.tdn import TdnError, get_computed_sheet

        message = ""
        for line in command_lines:
            references = list(re.finditer(r":(!?[^:]+):", line))
            formula = line
            result_line = line
            if references:
                if config.api is None or config.tdn_pat is None:
                    message += "Не настроено подключение к листам персонажей.\n"
                    continue
                platform_bindings = config.character_bindings.get(user.get_platform())
                character_id = (
                    platform_bindings.get(str(user.get_user_id()))
                    if platform_bindings is not None
                    else None
                )
                if character_id is None:
                    message += "Для вас не настроен персонаж.\n"
                    continue
                try:
                    sheet = get_computed_sheet(config.api, config.tdn_pat, character_id)
                except TdnError:
                    message += "Не удалось прочитать лист персонажа.\n"
                    continue

                resolved = {}
                failed = None
                for reference in references:
                    token = reference.group(1)
                    modifier = token.startswith("!")
                    key = token[1:] if modifier else token
                    if token in resolved:
                        continue
                    reason, value = _resolve_field(sheet, key)
                    if reason is not None:
                        failed = reason
                        break
                    if modifier:
                        value = apply_modifier(value)
                    resolved[token] = f"({value!r})"
                if failed is not None:
                    messages = {
                        "missing": "Поле персонажа не найдено.",
                        "ambiguous": "Поле персонажа неоднозначно.",
                        "non_numeric": "Поле персонажа не содержит числового значения.",
                    }
                    message += messages[failed] + "\n"
                    continue
                formula = re.sub(
                    r":(!?[^:]+):",
                    lambda match: resolved[match.group(1)],
                    formula,
                )
            result_line = formula
            clean_line = result_line
            sublines_with_results = []
            sublines = parse_line_on_sublines(clean_line)
            for subline in sublines:
                commands = parse_line_on_command(self.cp, subline)
                if commands is None:
                    sublines_with_results.append((subline, subline))
                    continue
                prefix, command, parameters = commands
                if command in self.commands:
                    result = self.dice_controller.execute_command(command, parameters, prefix)
                    sublines_with_results.append((subline, result))
                    log.write_and_print(sublines_with_results)
            try:
                formula = replace(formula, sublines_with_results)
            except:
                return None
            clean_formula = redecorate(formula)
            message += f"Результат броска {result_line}: {ne.evaluate(clean_formula)} ({formula}) \n"
        return message
