import ast
import re
from dataclasses import dataclass, field, asdict


@dataclass
class StaticAnalysisResult:
    line_count: int = 0
    effective_line_count: int = 0
    function_count: int = 0
    class_count: int = 0
    comment_ratio: float = 0.0
    has_main: bool = False
    has_docstring: bool = False
    has_try_except: bool = False
    has_file_io: bool = False
    has_input: bool = False
    has_test: bool = False
    syntax_valid: bool = True
    syntax_error: str = ""
    complexity_issues: list[str] = field(default_factory=list)
    style_issues: list[str] = field(default_factory=list)
    metrics: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


class CodeAnalyzer:
    """静态代码分析器，支持 Python 代码基础检查。"""

    def analyze(self, code: str, language: str = "python") -> StaticAnalysisResult:
        if language != "python":
            return self._analyze_generic(code)

        result = StaticAnalysisResult()
        lines = code.splitlines()
        result.line_count = len(lines)
        result.effective_line_count = sum(
            1 for line in lines if line.strip() and not line.strip().startswith("#")
        )

        if not code.strip():
            result.syntax_valid = False
            result.syntax_error = "代码为空"
            return result

        comment_lines = sum(
            1 for line in lines if line.strip().startswith("#") or line.strip().startswith("//")
        )
        result.comment_ratio = round(comment_lines / max(result.line_count, 1) * 100, 1)

        try:
            tree = ast.parse(code)
            result.syntax_valid = True
        except SyntaxError as e:
            result.syntax_valid = False
            result.syntax_error = f"第{e.lineno}行: {e.msg}"
            return result

        functions = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
        classes = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
        result.function_count = len(functions)
        result.class_count = len(classes)

        if tree.body and isinstance(tree.body[0], ast.Expr) and isinstance(tree.body[0].value, ast.Constant):
            if isinstance(tree.body[0].value.value, str):
                result.has_docstring = True

        for node in ast.walk(tree):
            if isinstance(node, ast.If):
                if isinstance(node.test, ast.Compare):
                    for comp in node.test.ops:
                        if isinstance(comp, ast.Eq):
                            result.has_main = True
            if isinstance(node, (ast.Try, ast.ExceptHandler)):
                result.has_try_except = True
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id == "open":
                    result.has_file_io = True
            if isinstance(node, ast.With):
                result.has_file_io = True

        result.has_input = bool(re.search(r"\binput\s*\(", code))
        result.has_test = bool(re.search(r"\b(test_\w+|unittest|pytest|assert\s+)", code, re.I))

        for func in functions:
            body_lines = (func.end_lineno or func.lineno) - func.lineno
            if body_lines > 50:
                result.complexity_issues.append(
                    f"函数 '{func.name}' 过长 ({body_lines} 行)，建议拆分"
                )

        if result.comment_ratio < 5:
            result.style_issues.append("注释率过低 (<5%)，建议添加必要注释")
        if result.function_count == 0 and result.class_count == 0:
            result.style_issues.append("未检测到函数或类定义，代码结构过于简单")
        if not result.has_docstring:
            result.style_issues.append("缺少模块级文档字符串")
        if result.effective_line_count <= 3:
            result.style_issues.append("有效代码行数极少，疑似未完成作业")

        result.metrics = {
            "avg_function_length": round(result.line_count / max(result.function_count, 1), 1),
            "code_to_comment_ratio": round(
                (result.line_count - comment_lines) / max(comment_lines, 1), 1
            ),
        }
        return result

    def _analyze_generic(self, code: str) -> StaticAnalysisResult:
        lines = code.splitlines()
        result = StaticAnalysisResult(line_count=len(lines))
        result.effective_line_count = sum(
            1 for l in lines if l.strip() and not l.strip().startswith("//") and not l.strip().startswith("#")
        )
        comment_lines = sum(1 for l in lines if l.strip().startswith("//") or l.strip().startswith("#"))
        result.comment_ratio = round(comment_lines / max(len(lines), 1) * 100, 1)
        result.function_count = len(re.findall(r"\b(function|def|func)\s+\w+", code))
        result.class_count = len(re.findall(r"\b(class|struct)\s+\w+", code))
        result.has_try_except = bool(re.search(r"\b(try|catch|except)\b", code))
        result.has_file_io = bool(re.search(r"\b(open|read|write|fstream)\b", code))
        result.has_input = bool(re.search(r"\b(input|scanf|cin)\b", code))
        result.has_test = bool(re.search(r"\b(test|assert|unittest)\b", code, re.I))
        return result
