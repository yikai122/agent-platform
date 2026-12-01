"""EXPAND 有界 tool-calling 环（M4 实现）。

约束：白名单 3 工具、最多 6 步、单行 20s、4000 token、重复调用检测、
越权 verdict 字段丢弃；终止后候选一律只进 MULTI，见 §11.1。
"""
