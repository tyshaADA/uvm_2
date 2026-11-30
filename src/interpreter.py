"""Интерпретатор УВМ (Вариант №2): память, базовые команды и АЛУ."""

import argparse
import json
from pathlib import Path
import sys
from typing import Callable, Dict, List, Tuple


CMD_SIZE = 4
MEMORY_SIZE = 1024
REGISTERS_COUNT = 32
RANGE_PARTS_COUNT = 2
MIN_ADDR = 0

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

DecodedCmd = Tuple[int, int, int, int]


class InterpreterError(Exception):
    """Исключение при ошибке выполнения программы в УВМ."""


class UVM:
    """Модель учебной виртуальной машины с объединенной памятью и АЛУ."""

    def __init__(self, mem_size: int = MEMORY_SIZE) -> None:
        """Инициализирует объединенную память и регистры УВМ."""
        self.memory: List[int] = [0] * mem_size
        self.registers: List[int] = [0] * REGISTERS_COUNT
        self.pc: int = 0
        self._handlers: Dict[int, Callable[[int, int, int], None]] = {
            OP_LOAD: self._exec_load,
            OP_READ: self._exec_read,
            OP_WRITE: self._exec_write,
            OP_ADD: self._exec_add,
        }

    def load_program(self, binary: bytes) -> int:
        """Загружает машинный код в начало объединенной памяти."""
        if len(binary) % CMD_SIZE != 0:
            raise InterpreterError("Размер бинарного файла не кратен 4 байтам.")
        cmd_count = len(binary) // CMD_SIZE
        if cmd_count > len(self.memory):
            raise InterpreterError("Программа не помещается в память УВМ.")
        for idx in range(cmd_count):
            offset = idx * CMD_SIZE
            chunk = binary[offset : offset + CMD_SIZE]
            self.memory[idx] = int.from_bytes(chunk, byteorder="little")
        return cmd_count

    def decode_word(self, word: int) -> DecodedCmd:
        """Декодирует 32-битное машинное слово в поля (A, B, C, D)."""
        op_code = word & MASK_OP
        field_b = (word >> SHIFT_B) & MASK_REG
        if op_code == OP_LOAD:
            field_c = (word >> SHIFT_C) & MASK_CONST
            return (op_code, field_b, field_c, 0)
        field_c = (word >> SHIFT_C) & MASK_REG
        field_d = (word >> SHIFT_D) & MASK_REG
        return (op_code, field_b, field_c, field_d)

    def run(self, cmd_count: int) -> None:
        """Выполняет основной цикл интерпретации команд."""
        self.pc = 0
        while self.pc < cmd_count:
            word = self.memory[self.pc]
            self.pc += 1
            op_code, field_b, field_c, field_d = self.decode_word(word)
            if op_code not in self._handlers:
                raise InterpreterError(f"Неизвестный код операции: {op_code}")
            self._handlers[op_code](field_b, field_c, field_d)

    def _exec_load(self, reg_b: int, const_c: int, _: int) -> None:
        """Загружает константу C в регистр B."""
        self.registers[reg_b] = const_c

    def _exec_read(self, reg_b: int, reg_c: int, _: int) -> None:
        """Читает значение из памяти по адресу registers[B] в registers[C]."""
        addr = self.registers[reg_b]
        self._check_addr(addr)
        self.registers[reg_c] = self.memory[addr]

    def _exec_write(self, reg_b: int, reg_c: int, _: int) -> None:
        """Записывает registers[B] в память по адресу registers[C]."""
        addr = self.registers[reg_c]
        self._check_addr(addr)
        self.memory[addr] = self.registers[reg_b]

    def _exec_add(self, reg_b: int, reg_c: int, reg_d: int) -> None:
        """Складывает memory[registers[B]] и registers[C] в registers[D]."""
        addr = self.registers[reg_b]
        self._check_addr(addr)
        self.registers[reg_d] = self.memory[addr] + self.registers[reg_c]

    def _check_addr(self, addr: int) -> None:
        """Проверяет корректность адреса памяти."""
        if addr < MIN_ADDR or addr >= len(self.memory):
            raise InterpreterError(f"Выход за пределы памяти: адрес {addr}.")

    def dump_memory(self, start: int, end: int) -> Dict[str, int]:
        """Возвращает срез памяти в виде словаря для сериализации в JSON."""
        self._check_addr(start)
        self._check_addr(end)
        return {str(addr): self.memory[addr] for addr in range(start, end + 1)}


def parse_range(range_str: str) -> Tuple[int, int]:
    """Разбирает строку диапазона адресов формата 'start:end'."""
    parts = range_str.split(":")
    if len(parts) != RANGE_PARTS_COUNT:
        raise InterpreterError("Диапазон должен иметь формат 'start:end'.")
    start, end = int(parts[0]), int(parts[1])
    if start > end:
        raise InterpreterError("Начальный адрес больше конечного.")
    return start, end


def parse_args(argv: List[str] | None = None) -> argparse.Namespace:
    """Разбирает аргументы командной строки интерпретатора."""
    parser = argparse.ArgumentParser(description="Интерпретатор УВМ.")
    parser.add_argument(
        "-i", "--input", required=True, type=Path, help="Входной bin-файл."
    )
    parser.add_argument(
        "-o", "--output", required=True, type=Path, help="Выходной JSON."
    )
    parser.add_argument(
        "-r", "--range", required=True, type=str, help="Диапазон start:end."
    )
    return parser.parse_args(argv)


def main(argv: List[str] | None = None) -> int:
    """Точка входа CLI-приложения интерпретатора."""
    args = parse_args(argv)
    if not args.input.is_file():
        print(f"Ошибка: файл '{args.input}' не найден.", file=sys.stderr)
        return EXIT_ERROR
    try:
        start, end = parse_range(args.range)
        uvm = UVM()
        cmd_count = uvm.load_program(args.input.read_bytes())
        uvm.run(cmd_count)
        dump_data = uvm.dump_memory(start, end)
        json_text = json.dumps(dump_data, indent=2)
        args.output.write_text(json_text, encoding="utf-8")
        return EXIT_SUCCESS
    except (InterpreterError, ValueError) as exc:
        print(f"Ошибка исполнения: {exc}", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())