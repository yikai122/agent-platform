"""图节点实现（M4 实现）。

行列结果只由 DECIDE 产出；模型只能在 EXPAND 里产候选（§11.0 分层不变式）。

EXPAND 有界 tool-calling 环约束：白名单工具、最多 6 步、单行 20s、4000 token、
重复调用检测、越权 verdict 字段丢弃；终止后候选一律只进 MULTI（§11.1）。
"""
