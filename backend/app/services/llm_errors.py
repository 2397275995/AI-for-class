"""大模型评价相关异常。"""


class LLMNotConfiguredError(Exception):
    """未配置 LLM API Key。"""


class LLMEvaluationError(Exception):
    """大模型评价调用或解析失败。"""

    def __init__(self, message: str, raw_response: str = ""):
        super().__init__(message)
        self.raw_response = raw_response
