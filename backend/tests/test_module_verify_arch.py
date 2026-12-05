"""内核纯度门禁（TESTING §3）：``kernel/`` 只允许标准库与包内相对导入。

引入 fastapi/sqlalchemy/httpx/app.* 会把 I/O 与判定耦合，破坏可回放与可单测。
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

KERNEL_DIR = Path(__file__).resolve().parents[1] / "app" / "plugin" / "module_verify" / "kernel"

ALLOWED_STDLIB_ROOTS = {
    "__future__",
    "collections",
    "dataclasses",
    "decimal",
    "difflib",
    "enum",
    "functools",
    "hashlib",
    "itertools",
    "json",
    "math",
    "re",
    "statistics",
    "typing",
    "unicodedata",
}

KERNEL_FILES = sorted(KERNEL_DIR.glob("*.py"))


def test_kernel_has_modules() -> None:
    names = {path.name for path in KERNEL_FILES}
    assert {"__init__.py", "normalize.py", "match.py", "decide.py", "reasons.py"} <= names


@pytest.mark.parametrize("path", KERNEL_FILES, ids=lambda path: path.name)
def test_kernel_imports_only_stdlib(path: Path) -> None:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                assert root in ALLOWED_STDLIB_ROOTS, f"{path.name} 引入了非标准库依赖: {alias.name}"
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                continue  # 包内相对导入
            root = (node.module or "").split(".")[0]
            assert root in ALLOWED_STDLIB_ROOTS, f"{path.name} 引入了非标准库依赖: {node.module}"
