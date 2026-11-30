@echo off
if "%1"=="asm" (
    shift
    python -m src.assembler %1 %2 %3 %4 %5
) else if "%1"=="interp" (
    shift
    python -m src.interpreter %1 %2 %3 %4 %5
) else (
    pytest -v
)