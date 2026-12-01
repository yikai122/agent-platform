"""replay 重放（M4 实现）。

按 ``verify_trace`` 记录的决策序列重放工具调用，不调模型（model_calls 必须为 0），
数据日期/规则版本不一致时拒绝 replay，见 §11.2。
"""
