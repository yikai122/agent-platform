"""LangGraph 图定义（M4 实现）。

节点：BLOCK / DECIDE / EXPAND / EMIT；条件边：DECIDE→EXPAND（候选不足）、
EXPAND→BLOCK（有新候选）、DECIDE→EMIT（候选充足），见 §11.0。
"""
