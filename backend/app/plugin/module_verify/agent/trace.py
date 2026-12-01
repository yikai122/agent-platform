"""trace 采集（M4 实现）。

每行一个缓冲（≤6 步），行进入 EMIT 前一次性写入 ``verify_trace``（行独立事务）；
写入失败重试 1 次，仍失败则该行 UNABLE + TRACE_WRITE_FAILED，见 §11.5。
"""
