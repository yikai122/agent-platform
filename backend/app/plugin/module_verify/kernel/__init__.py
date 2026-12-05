"""判定内核：只依赖标准库与自身，禁止 ``fastapi/sqlalchemy/httpx/app.*``。

纯度由 ``tests/test_module_verify_arch.py`` 守卫；归一化、匹配、判定与原因码
都只在这里实现，服务层与适配器不得复制判定逻辑。
"""
