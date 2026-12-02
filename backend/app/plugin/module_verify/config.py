"""名单核验运行时配置（P0-A）。

规则阈值属于规则内核（``kernel/decide.py``）；本文件只放作业与导入的运行时约束。
配置快照（``config_snapshot``）在数据模型补齐后于此扩展，不另建配置中心（ADR-14）。
"""

RULE_VERSION = "r1"
MAX_FILE_SIZE = 10 * 1024 * 1024  # NFR-SEC-07：单文件 10MB
MAX_IMPORT_ROWS = 10_000  # PLAN 规模假设：单次导入 ≤ 1 万行
ALLOWED_SUFFIXES = frozenset({".csv", ".xlsx"})
