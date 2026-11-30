"""Ассемблер УВМ (Вариант №2): трансляция в промежуточный и машинный код."""

import argparse
from pathlib import Path
import sys
from typing import Any, Callable, Dict, List, Tuple
import yaml


CMD_SIZE = 4
OP_LOAD = 16
OP_READ = 12
OP_WRITE = 53
OP_ADD = 58

SHIFT_B = 6
SHIFT_C = 11
SHIFT_D = 16

MASK_OP = 0x3F
MASK_REG = 0x1F
MASK_CONST = 0x3FF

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


def encode_instruction(instr: Instruction) -> bytes:
    """Кодирует одну промежуточную команду в 4 байта машинного кода."""
    mnemonic, f = instr
    word = f["A"] & MASK_OP
    word |= (f["B"] & MASK_REG) << SHIFT_B
    if mnemonic == "load_const":
        word |= (f["C"] & MASK_CONST) << SHIFT_C
    elif mnemonic in ("read_mem", "write_mem"):
        word |= (f["C"] & MASK_REG) << SHIFT_C
    elif mnemonic == "add":
        word |= (f["C"] & MASK_REG) << SHIFT_C
        word |= (f["D"] & MASK_REG) << SHIFT_D
    return word.to_bytes(CMD_SIZE, byteorder="little")


def assemble(source_text: str) -> Tuple[List[Instruction], bytes]:
    """Транслирует текст программы в промежуточный и бинарный форматы."""
    ir = parse_program(source_text)
    binary = b"".join(encode_instruction(instr) for instr in ir)
    return ir, binary


def format_bytes(data: bytes) -> str:
    """Форматирует машинный код в виде шестнадцатеричных байтов по командам."""
    lines: List[str] = []
    for idx in range(0, len(data), CMD_SIZE):
        chunk = data[idx : idx + CMD_SIZE]
        hex_bytes = [f"0x{byte:02X}" for byte in chunk]
        lines.append(", ".join(hex_bytes))
    return "\n".join(lines)


def parse_args(argv: List[str] | None = None) -> argparse.Namespace:
    """Разбирает аргументы командной строки ассемблера."""
    parser = argparse.ArgumentParser(description="Ассемблер УВМ (Вариант №2).")
    parser.add_argument(
        "-i", "--input", required=True, type=Path, help="Входной файл YAML."
    )
    parser.add_argument(
        "-o", "--output", required=True, type=Path, help="Выходной bin-файл."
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
        _, binary = assemble(source_text)
        args.output.write_bytes(binary)
        print(f"Размер двоичного файла: {len(binary)} байт.")
        if args.test:
            print(format_bytes(binary))
        return EXIT_SUCCESS
    except (AssemblerError, yaml.YAMLError) as exc:
        print(f"Ошибка ассемблирования: {exc}", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())