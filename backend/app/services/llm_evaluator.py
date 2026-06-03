import json
import re
import httpx

from app.config import get_settings
from app.services.code_analyzer import StaticAnalysisResult
from app.services.llm_errors import LLMNotConfiguredError, LLMEvaluationError

settings = get_settings()

SYSTEM_PROMPT = """你是一位资深软件工程实训指导教师，擅长代码审查与教学评价。
你的任务是根据作业要求对学生代码进行严格、客观的评价。
必须基于代码实际内容判断，不得因语法正确就给出高分。
输出必须是合法 JSON，不要包含 markdown 代码块或其他多余文字。"""

REQUIREMENT_PROMPT = """请作为代码审查专家，逐项判断学生代码是否满足作业要求。

## 作业标题
{title}

## 作业要求
{requirements}

## 编程语言
{language}

## 静态分析辅助信息（仅供参考）
{static_analysis}

## 学生代码
```{language}
{code}
```

请完成以下任务：
1. 将作业要求拆分为独立检查项（若已有编号则沿用）
2. 逐项判断代码是否真正实现该要求（不能只看关键词，要看功能逻辑）
3. 判断是否为敷衍提交（如仅 print("hello world")、空壳代码等）

严格返回 JSON：
{{
  "items": [
    {{
      "text": "要求描述",
      "fulfilled": true或false,
      "detail": "判断理由，引用代码中的具体证据或说明缺失内容"
    }}
  ],
  "fulfillment_rate": 0到100的完成度百分比,
  "is_trivial": true或false,
  "trivial_reason": "若为敷衍提交则说明原因，否则为空字符串"
}}"""

SCORING_PROMPT = """请根据作业要求符合度分析结果，对学生代码进行四维评分。

## 作业标题
{title}

## 作业要求
{requirements}

## 静态分析
{static_analysis}

## 大模型要求符合度分析
{requirement_report}

## 学生代码
```{language}
{code}
```

## 评分标准（每项 0-25 分，总分 100）
1. **correctness_score 正确性**：是否实现作业核心功能（权重最高）
   - 敷衍代码（如仅 hello world）正确性应 ≤ 3 分
   - 完全未满足功能要求时，四项总分不应超过 30 分
2. **readability_score 可读性**：命名、结构、逻辑清晰度
3. **architecture_score 架构设计**：模块化、面向对象、可扩展性
4. **style_score 代码规范**：注释、文档、编码规范

## 输出要求
- strengths / weaknesses / suggestions 用中文，每条以 "• " 开头，换行分隔
- total_score 等于四项分数之和
- 评分必须与 requirement_report 中的分析结论一致

严格返回 JSON：
{{
  "correctness_score": 0-25,
  "readability_score": 0-25,
  "architecture_score": 0-25,
  "style_score": 0-25,
  "total_score": 0-100,
  "summary": "2-3句总体评价",
  "strengths": "• 优点1\\n• 优点2",
  "weaknesses": "• 不足1\\n• 不足2",
  "suggestions": "• 建议1\\n• 建议2"
}}"""


class LLMEvaluator:
    """基于大模型的代码评价引擎（两阶段：要求判别 → 综合评分）。"""

    async def evaluate(
        self,
        code: str,
        title: str,
        requirements: str,
        language: str,
        static_result: StaticAnalysisResult,
    ) -> dict:
        if not settings.llm_api_key or settings.llm_api_key in ("", "your-llm-api-key"):
            raise LLMNotConfiguredError(
                "未配置 LLM_API_KEY，请在 backend/.env 中设置大模型 API 密钥"
            )

        static_json = json.dumps(static_result.to_dict(), ensure_ascii=False, indent=2)
        req_text = requirements or "无特殊要求，请根据作业标题判断完成度"
        code_snippet = code[:12000]

        # 阶段一：大模型要求符合度判别
        req_report = await self._llm_check_requirements(
            code=code_snippet,
            title=title,
            requirements=req_text,
            language=language,
            static_json=static_json,
        )

        # 阶段二：大模型综合评分
        score_result = await self._llm_score(
            code=code_snippet,
            title=title,
            requirements=req_text,
            language=language,
            static_json=static_json,
            req_report=req_report,
        )

        score_result["requirement_report"] = req_report
        score_result["evaluation_mode"] = "llm"
        score_result["llm_model"] = settings.llm_model
        return score_result

    async def _llm_check_requirements(
        self,
        code: str,
        title: str,
        requirements: str,
        language: str,
        static_json: str,
    ) -> dict:
        prompt = REQUIREMENT_PROMPT.format(
            title=title or "未命名作业",
            requirements=requirements,
            language=language,
            static_analysis=static_json,
            code=code,
        )
        raw = await self._call_llm(prompt, stage="requirement_check")
        data = self._parse_json(raw, stage="要求符合度判别")

        items = data.get("items", [])
        if not isinstance(items, list):
            raise LLMEvaluationError("大模型返回的要求检查格式无效", raw)

        normalized_items = []
        for item in items:
            normalized_items.append({
                "text": str(item.get("text", "")),
                "fulfilled": bool(item.get("fulfilled", False)),
                "detail": str(item.get("detail", "")),
            })

        fulfillment_rate = float(data.get("fulfillment_rate", 0))
        fulfillment_rate = max(0.0, min(100.0, fulfillment_rate))

        return {
            "items": normalized_items,
            "fulfillment_rate": round(fulfillment_rate, 1),
            "is_trivial": bool(data.get("is_trivial", False)),
            "trivial_reason": str(data.get("trivial_reason", "")),
        }

    async def _llm_score(
        self,
        code: str,
        title: str,
        requirements: str,
        language: str,
        static_json: str,
        req_report: dict,
    ) -> dict:
        prompt = SCORING_PROMPT.format(
            title=title or "未命名作业",
            requirements=requirements,
            language=language,
            static_analysis=static_json,
            requirement_report=json.dumps(req_report, ensure_ascii=False, indent=2),
            code=code,
        )
        raw = await self._call_llm(prompt, stage="scoring")
        data = self._parse_json(raw, stage="综合评分")

        scores = {}
        for key in ["correctness_score", "readability_score", "architecture_score", "style_score"]:
            scores[key] = self._clamp(float(data.get(key, 0)), 0, 25)

        total = round(sum(scores.values()), 1)
        llm_total = float(data.get("total_score", total))
        if abs(llm_total - total) > 2:
            total = round(sum(scores.values()), 1)

        return {
            **scores,
            "total_score": total,
            "summary": str(data.get("summary", "")),
            "strengths": self._format_points(data.get("strengths", "")),
            "weaknesses": self._format_points(data.get("weaknesses", "")),
            "suggestions": self._format_points(data.get("suggestions", "")),
            "llm_raw_response": raw,
        }

    async def _call_llm(self, user_prompt: str, stage: str) -> str:
        payload = {
            "model": settings.llm_model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
        }

        try:
            async with httpx.AsyncClient(timeout=90) as client:
                response = await client.post(
                    f"{settings.llm_base_url.rstrip('/')}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {settings.llm_api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                if response.status_code == 400 and "response_format" in response.text:
                    payload.pop("response_format", None)
                    response = await client.post(
                        f"{settings.llm_base_url.rstrip('/')}/chat/completions",
                        headers={
                            "Authorization": f"Bearer {settings.llm_api_key}",
                            "Content-Type": "application/json",
                        },
                        json=payload,
                    )
                response.raise_for_status()
                body = response.json()
                return body["choices"][0]["message"]["content"]
        except httpx.HTTPStatusError as e:
            detail = e.response.text[:300] if e.response else str(e)
            raise LLMEvaluationError(
                f"大模型 API 调用失败 ({stage}): HTTP {e.response.status_code} - {detail}"
            ) from e
        except httpx.RequestError as e:
            raise LLMEvaluationError(f"大模型网络请求失败 ({stage}): {e}") from e
        except (KeyError, IndexError) as e:
            raise LLMEvaluationError(f"大模型响应格式异常 ({stage}): {e}") from e

    def _parse_json(self, content: str, stage: str) -> dict:
        content = content.strip()
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            match = re.search(r"\{[\s\S]*\}", content)
            if match:
                try:
                    return json.loads(match.group())
                except json.JSONDecodeError:
                    pass
        raise LLMEvaluationError(f"大模型返回的 JSON 无法解析 ({stage})", content)

    @staticmethod
    def _clamp(value: float, low: float, high: float) -> float:
        return round(max(low, min(high, value)), 1)

    @staticmethod
    def _format_points(text: str) -> str:
        if not text:
            return ""
        lines = []
        for line in str(text).splitlines():
            line = line.strip()
            if not line:
                continue
            if not line.startswith("•"):
                line = f"• {line.lstrip('-*').strip()}"
            lines.append(line)
        return "\n".join(lines)

    @staticmethod
    def is_configured() -> bool:
        key = settings.llm_api_key
        return bool(key and key not in ("", "your-llm-api-key"))
