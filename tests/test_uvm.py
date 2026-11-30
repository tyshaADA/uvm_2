"""Модульные тесты для ассемблера и интерпретатора УВМ (Вариант №2)."""

from pathlib import Path
import pytest

from src.assembler import AssemblerError, assemble
from src.interpreter import UVM, InterpreterError


SPEC_BYTES = bytes([
    0x50, 0x5A, 0x06, 0x00,
    0x0C, 0xB6, 0x00, 0x00,
    0xF5, 0xD5, 0x00, 0x00,
    0xFA, 0xB7, 0x1D, 0x00,
])

RESULT_ADDR = 51
EXPECTED_ADD = 225
EXPECTED_COPY = [10, 20, 30, 40]
EXPECTED_VEC_9 = [11, 22, 33, 44, 55, 66, 77, 88, 99]
EXPECTED_EX1 = [500, 600, 700]
EXPECTED_EX2 = [18, 36, 72]
EXPECTED_EX3 = [1023, 1023, 1024]


def _run_yaml_file(yaml_path: str) -> UVM:
    """Ассемблирует и выполняет YAML-программу, возвращая состояние УВМ."""
    source = Path(yaml_path).read_text(encoding="utf-8")
    _, binary = assemble(source)
    uvm = UVM()
    count = uvm.load_program(binary)
    uvm.run(count)
    return uvm


def test_assembler_spec_bytes() -> None:
    """Проверяет совпадение машинного кода с тестом спецификации."""
    source = Path("tests/spec_test.yaml").read_text(encoding="utf-8")
    _, binary = assemble(source)
    assert binary == SPEC_BYTES


def test_copy_array_program() -> None:
    """Проверяет программу копирования массива (Этап 3)."""
    uvm = _run_yaml_file("tests/copy_array.yaml")
    copied = [uvm.memory[addr] for addr in range(200, 204)]
    assert copied == EXPECTED_COPY


def test_add_operation_program() -> None:
    """Проверяет работу команды сложения в АЛУ (Этап 4)."""
    uvm = _run_yaml_file("tests/test_add_op.yaml")
    assert uvm.memory[RESULT_ADDR] == EXPECTED_ADD


def test_vector_add_length_nine() -> None:
    """Проверяет поэлементное сложение векторов длины 9 (Этап 5)."""
    uvm = _run_yaml_file("tests/vector_add_main.yaml")
    result = [uvm.memory[addr] for addr in range(300, 309)]
    assert result == EXPECTED_VEC_9


@pytest.mark.parametrize(
    ("file_path", "expected"),
    [
        ("tests/example_1.yaml", EXPECTED_EX1),
        ("tests/example_2.yaml", EXPECTED_EX2),
        ("tests/example_3.yaml", EXPECTED_EX3),
    ],
)
def test_three_examples(file_path: str, expected: list[int]) -> None:
    """Проверяет три примера программ с различными данными (Этап 5)."""
    uvm = _run_yaml_file(file_path)
    result = [uvm.memory[addr] for addr in range(150, 153)]
    assert result == expected


def test_assembler_invalid_command() -> None:
    """Проверяет выброс ошибки при неизвестной команде."""
    with pytest.raises(AssemblerError):
        assemble("- {cmd: unknown_cmd, b: 1, c: 2}")


def test_interpreter_out_of_bounds() -> None:
    """Проверяет защиту от выхода адреса за пределы памяти."""
    src = "- {cmd: load_const, b: 0, c: 999}\n- {cmd: read_mem, b: 0, c: 1}"
    _, binary = assemble(src)
    uvm = UVM(mem_size=10)
    count = uvm.load_program(binary)
    with pytest.raises(InterpreterError):
        uvm.run(count)