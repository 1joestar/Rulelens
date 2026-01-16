import os
from typing import Dict, Any, List, Optional
from .llm_utils import get_openai_client


class ComplianceExplainer:
    def __init__(self, api_key: str = None, model: str = "glm-4-plus", provider: str = "zhipu", base_url: str = None):
        if api_key is None:
            if provider == "zhipu":
                api_key = os.getenv("ZHIPUAI_API_KEY")
            elif provider == "aliyun":
                api_key = os.getenv("DASHSCOPE_API_KEY")
            elif provider == "deepseek":
                api_key = os.getenv("DEEPSEEK_API_KEY")
            elif provider == "bytedance":
                api_key = os.getenv("VOLCENGINE_API_KEY")

        if not api_key:
            raise ValueError(f"API Key for {provider} is not set.")
            
        self.client = get_openai_client(provider, api_key, base_url)
        self.model = model
        self.prompt_template = self._load_prompt_template()

    def _load_prompt_template(self) -> str:
        prompt_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "prompts", "explain_prompt.txt")
        try:
            with open(prompt_path, "r", encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            return self._get_default_prompt()

    def _get_default_prompt(self) -> str:
        return (
            "你是合规说明生成助手。根据已确定的合规判断结果与命中的制度条款，生成清晰、可解释的说明。"
            "说明需包含：\n"
            "1) 合规结论（合规/不合规/无法判断）\n"
            "2) 命中的制度条款（列出编号与引用）\n"
            "3) 违规点的具体原因（如有）\n"
            "4) 是否允许审批以及建议（如规则涵盖）\n"
            "如果提供了制度原文片段，请在说明中引用关键条款内容。\n"
            "请用简洁中文输出，不要改变裁决结果。"
        )

    def explain(self, result: Any, applicable_rules: List[Dict[str, Any]], kb_context: Optional[List[Dict[str, Any]]] = None) -> str:
        if isinstance(result, dict):
            judgement = {
                "is_compliant": result.get("is_compliant"),
                "can_judge": result.get("can_judge"),
                "violated_rules": result.get("violated_rules", []),
                "matched_rules": result.get("matched_rules", []),
                "reason": result.get("reason", ""),
            }
        else:
            judgement = {
                "is_compliant": getattr(result, "is_compliant", None),
                "can_judge": getattr(result, "can_judge", None),
                "violated_rules": getattr(result, "violated_rules", []),
                "matched_rules": getattr(result, "matched_rules", []),
                "reason": getattr(result, "reason", ""),
            }
        payload = {
            "judgement": judgement,
            "rules": applicable_rules,
        }
        if kb_context:
            payload["kb_context"] = [
                {"filename": k.get("filename"), "content": k.get("content")}
                for k in kb_context
            ]
        user_input = self.prompt_template + "\n\n" + "数据：" + str(payload)
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "你是合规说明生成助手。必须保持既定裁决不变，仅做解释。"},
                    {"role": "user", "content": user_input},
                ],
                temperature=0.2,
                max_tokens=800,
            )
            return response.choices[0].message.content.strip()
        except Exception:
            return "说明生成失败：请稍后重试。"
