"""Ассемблер УВМ (Вариант №2): трансляция в промежуточное представление."""

import argparse
from pathlib import Path
import sys
from typing import Any, Callable, Dict, List, Tuple
import yaml


OP_LOAD = 16
OP_READ = 12
OP_WRITE = 53
OP_ADD = 58

EXIT_SUCCESS = 0
EXIT_ERROR = 1

Instruction = Tuple[str, Dict[str, int]]


class AssemblerError(Exception):
    """Исключение при ошибке в исходном коде ассемблера."""


def _parse_load(item: Dict[str, Any]) -> Instruction:
    """Формирует промежуточное представление команды load_const."""
    fields = {"A": OP_LOAD, "B": int(item["b"]), "C": int(item["c"])}
    return ("load_const", fields)


def _parse_read(item: Dict[str, Any]) -> Instruction:
    """Формирует промежуточное представление команды read_mem."""
    fields = {"A": OP_READ, "B": int(item["b"]), "C": int(item["c"])}
    return ("read_mem", fields)


def _parse_write(item: Dict[str, Any]) -> Instruction:
    """Формирует промежуточное представление команды write_mem."""
    fields = {"A": OP_WRITE, "B": int(item["b"]), "C": int(item["c"])}
    return ("write_mem", fields)


def _parse_add(item: Dict[str, Any]) -> Instruction:
    """Формирует промежуточное представление команды add."""
    fields = {
        "A": OP_ADD,
        "B": int(item["b"]),
        "C": int(item["c"]),
        "D": int(item["d"]),
    }
    return ("add", fields)


PARSERS: Dict[str, Callable[[Dict[str, Any]], Instruction]] = {
    "load_const": _parse_load,
    "read_mem": _parse_read,
    "write_mem": _parse_write,
    "add": _parse_add,
}


def parse_program(source_text: str) -> List[Instruction]:
    """Разбирает YAML-текст программы в список промежуточных команд."""
    raw_data = yaml.safe_load(source_text)
    if not raw_data:
        return []
    if not isinstance(raw_data, list):
        raise AssemblerError("Программа должна быть списком команд.")
    return [_parse_single_command(item) for item in raw_data]


def _parse_single_command(item: Any) -> Instruction:
    """Проверяет и преобразует одну команду из словаря YAML."""
    if not isinstance(item, dict) or "cmd" not in item:
        raise AssemblerError("Каждая команда должна содержать ключ 'cmd'.")
    cmd_name = str(item["cmd"])
    if cmd_name not in PARSERS:
        raise AssemblerError(f"Неизвестная команда: {cmd_name}")
    try:
        return PARSERS[cmd_name](item)
    except (KeyError, ValueError, TypeError) as exc:
        raise AssemblerError(f"Неверные операнды в {cmd_name}.") from exc


def format_ir(instructions: List[Instruction]) -> str:
    """Форматирует промежуточное представление в виде полей и значений."""
    lines: List[str] = []
    for mnemonic, fields in instructions:
        parts = [f"{key}={val}" for key, val in fields.items()]
        lines.append(f"{mnemonic}: ({', '.join(parts)})")
    return "\n".join(lines)


def parse_args(argv: List[str] | None = None) -> argparse.Namespace:
    """Разбирает аргументы командной строки ассемблера."""
    parser = argparse.ArgumentParser(description="Ассемблер УВМ (Вариант №2).")
    parser.add_argument(
        "-i", "--input", required=True, type=Path, help="Входной файл YAML."
    )
    parser.add_argument(
        "-o", "--output", required=True, type=Path, help="Выходной файл."
    )
    parser.add_argument(
        "-t", "--test", action="store_true", help="Режим тестирования."
    )
    return parser.parse_args(argv)


def main(argv: List[str] | None = None) -> int:
    """Точка входа CLI-приложения ассемблера."""
    args = parse_args(argv)
    if not args.input.is_file():
        print(f"Ошибка: файл '{args.input}' не найден.", file=sys.stderr)
        return EXIT_ERROR
    try:
        source_text = args.input.read_text(encoding="utf-8")
        ir = parse_program(source_text)
        if args.test:
            print(format_ir(ir))
        return EXIT_SUCCESS
    except (AssemblerError, yaml.YAMLError) as exc:
        print(f"Ошибка ассемблирования: {exc}", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())