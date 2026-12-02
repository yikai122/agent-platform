"""架构门禁：内核必须保持纯领域，不依赖框架、IO 与上层包。

规则见 docs/design/TEST.md §3「内核纯度」：``kernel/`` 只允许标准库与自身相对导入。
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

KERNEL_DIR = Path(__file__).resolve().parents[1] / "app" / "plugin" / "module_verify" / "kernel"
ALLOWED_ROOTS = frozenset(sys.stdlib_module_names) | {"__future__"}


def _absolute_import_roots(path: Path) -> set[str]:
    """收集文件中的所有绝对导入顶层模块名；相对导入视为内核内部依赖。"""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            roots.add(node.module.split(".")[0])
    return roots


def test_kernel_imports_are_pure() -> None:
    """kernel/ 只能依赖标准库与自身，不能被框架或上层包污染。"""
    assert KERNEL_DIR.is_dir(), f"内核目录不存在: {KERNEL_DIR}"
    violations = [
        f"{path.name} imports {root}"
        for path in sorted(KERNEL_DIR.glob("*.py"))
        for root in _absolute_import_roots(path) - ALLOWED_ROOTS
    ]
    assert not violations, "内核导入违规: " + "; ".join(violations)
