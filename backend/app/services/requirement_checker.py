import re
from dataclasses import dataclass, field


@dataclass
class RequirementCheck:
    text: str
    fulfilled: bool
    detail: str = ""


@dataclass
class RequirementReport:
    items: list[RequirementCheck] = field(default_factory=list)
    fulfillment_rate: float = 0.0
    is_trivial: bool = False
    trivial_reason: str = ""

    def to_dict(self) -> dict:
        return {
            "items": [{"text": i.text, "fulfilled": i.fulfilled, "detail": i.detail} for i in self.items],
            "fulfillment_rate": self.fulfillment_rate,
            "is_trivial": self.is_trivial,
            "trivial_reason": self.trivial_reason,
        }


# 常见实训要求关键词 → 代码特征检测规则
KEYWORD_RULES: list[tuple[str, list[str], str]] = [
    ("类", [r"\bclass\s+\w+"], "未定义类"),
    ("函数", [r"\bdef\s+\w+", r"\bfunction\s+\w+"], "未定义函数"),
    ("增删改查", [r"\b(add|create|insert|delete|remove|update|edit|search|find|query|get|list|增|删|改|查)\w*"], "未见增删改查相关逻辑"),
    ("异常处理", [r"\btry\s*:", r"\bexcept\b", r"\bcatch\s*\("], "缺少异常处理"),
    ("文件", [r"\bopen\s*\(", r"\bwith\s+open", r"\bread\s*\(", r"\bwrite\s*\(", r"\bjson\.(load|dump)"], "未见文件读写"),
    ("持久化", [r"\bopen\s*\(", r"\bwith\s+open", r"\bsave\b", r"\bload\b", r"\bjson\b", r"\bpickle\b"], "未见数据持久化"),
    ("输入", [r"\binput\s*\(", r"\bscanner\b", r"\bcin\s*>>"], "缺少用户输入"),
    ("测试", [r"\btest_\w+", r"\bunittest\b", r"\bpytest\b", r"\bassert\b"], "缺少测试代码"),
    ("注释", [r"#.*\S", r'"""', r"'''"], "注释不足"),
    ("除法", [r"[\/\%]", r"\bdivide\b"], "未见除法运算"),
    ("运算", [r"[\+\-\*\/]", r"\badd\b", r"\bsubtract\b", r"\bmultiply\b", r"\bdivide\b"], "未见运算逻辑"),
]


class RequirementChecker:
    """对照作业要求检查代码完成度。"""

    def check(self, code: str, requirements: str, static: dict) -> RequirementReport:
        report = RequirementReport()
        code_lower = code.lower()
        effective_lines = self._effective_lines(code)

        # 检测敷衍提交
        if self._is_trivial(code, static, effective_lines):
            report.is_trivial = True
            report.trivial_reason = (
                f"代码仅 {effective_lines} 行有效内容，无函数/类封装，"
                "明显未完成作业要求，属于敷衍提交"
            )

        # 解析作业要求条目
        req_lines = self._parse_requirements(requirements)
        if not req_lines:
            req_lines = self._infer_from_title(requirements)

        for req_text in req_lines:
            fulfilled, detail = self._check_single(req_text, code, code_lower, static)
            report.items.append(RequirementCheck(text=req_text, fulfilled=fulfilled, detail=detail))

        if report.items:
            fulfilled_count = sum(1 for i in report.items if i.fulfilled)
            report.fulfillment_rate = round(fulfilled_count / len(report.items) * 100, 1)
        else:
            report.fulfillment_rate = 0.0 if report.is_trivial else self._heuristic_rate(static)

        return report

    def _effective_lines(self, code: str) -> int:
        count = 0
        for line in code.splitlines():
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                count += 1
        return count

    def _is_trivial(self, code: str, static: dict, effective_lines: int) -> bool:
        if not code.strip():
            return True
        func_count = static.get("function_count", 0)
        class_count = static.get("class_count", 0)
        line_count = static.get("line_count", 0)

        # 单行 print 类敷衍代码
        if effective_lines <= 2 and func_count == 0 and class_count == 0:
            return True
        # 极少行且无结构
        if effective_lines <= 5 and func_count == 0 and class_count == 0 and line_count <= 8:
            return True
        # 只有 hello world 类演示
        if re.match(r'^\s*print\s*\(\s*["\']hello\s*world["\']\s*\)\s*$', code.strip(), re.I):
            return True
        return False

    def _parse_requirements(self, requirements: str) -> list[str]:
        if not requirements or not requirements.strip():
            return []
        lines = []
        for line in requirements.splitlines():
            cleaned = re.sub(r"^[\d\.\、\-\*\s]+", "", line.strip())
            if len(cleaned) >= 4:
                lines.append(cleaned)
        return lines

    def _infer_from_title(self, text: str) -> list[str]:
        return []

    def _check_single(self, req_text: str, code: str, code_lower: str, static: dict) -> tuple[bool, str]:
        req_lower = req_text.lower()

        for keyword, patterns, fail_msg in KEYWORD_RULES:
            if keyword in req_text or keyword in req_lower:
                if any(re.search(p, code, re.I) for p in patterns):
                    return True, f"检测到与「{keyword}」相关的实现"
                return False, fail_msg

        # 特定要求文本匹配
        if "student" in req_lower or "学生" in req_text:
            if re.search(r"\bclass\s+\w*[Ss]tudent\w*", code) or "student" in code_lower:
                return True, "检测到 Student 类或相关定义"
            return False, "未找到 Student 类定义"

        if "封装" in req_text:
            if static.get("function_count", 0) >= 2:
                return True, f"包含 {static['function_count']} 个函数"
            return False, "函数封装不足"

        if "注释" in req_text:
            if static.get("comment_ratio", 0) >= 5 or static.get("has_docstring"):
                return True, "包含注释或文档字符串"
            return False, "注释率过低"

        # 默认：要求关键词是否出现在代码中
        keywords = re.findall(r"[\u4e00-\u9fff]{2,}|[a-zA-Z_]{3,}", req_text)
        matched = sum(1 for kw in keywords if kw.lower() in code_lower or kw in code)
        if keywords and matched / len(keywords) >= 0.3:
            return True, "代码中包含部分要求相关关键词"
        return False, "未检测到与该要求相关的实现"

    def _heuristic_rate(self, static: dict) -> float:
        score = 0.0
        if static.get("syntax_valid"):
            score += 20
        score += min(static.get("function_count", 0) * 10, 30)
        score += min(static.get("class_count", 0) * 15, 30)
        if static.get("has_docstring"):
            score += 10
        if static.get("comment_ratio", 0) >= 5:
            score += 10
        return min(score, 100.0)
