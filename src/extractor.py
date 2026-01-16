import os
from typing import Dict, Any
import json
import csv
import re
from .llm_utils import get_openai_client


class BusinessFactExtractor:
    def __init__(self, api_key: str = None, model: str = "glm-4-plus", provider: str = "zhipu", base_url: str = None):
        if api_key is None:
            # Try to get from env based on provider, fallback to ZHIPUAI_API_KEY for backward compatibility
            if provider == "zhipu":
                api_key = os.getenv("ZHIPUAI_API_KEY")
            elif provider == "aliyun":
                api_key = os.getenv("DASHSCOPE_API_KEY")
            elif provider == "deepseek":
                api_key = os.getenv("DEEPSEEK_API_KEY")
            elif provider == "bytedance":
                api_key = os.getenv("VOLCENGINE_API_KEY")
        
        if not api_key:
             # Just a warning or let the client fail? Better to raise if strictly needed, 
             # but for now let's allow it to fail at call time or raise here if we want strictness.
             # Given the previous code raised ValueError, we should keep that behavior but generic.
             raise ValueError(f"API Key for {provider} is not set. Please provide it via parameter or environment variable.")

        self.client = get_openai_client(provider, api_key, base_url)
        self.model = model
        self.prompt_template = self._load_prompt_template()

    def _load_prompt_template(self) -> str:
        prompt_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "prompts", "extract_prompt.txt")
        try:
            with open(prompt_path, "r", encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            return self._get_default_prompt()

    def _get_default_prompt(self) -> str:
        return """你是一个专业的金融业务事实抽取助手。请从给定的自然语言业务描述中，提取结构化的业务事实信息。

请严格按照以下JSON格式输出，不要添加任何其他内容：

{
  "business_type": "业务品种（如：外汇衍生品、利率互换等）",
  "counterparty_type": "对手方类型（如：银行、券商、企业等）",
  "tenor_years": "期限（年数，数字）",
  "amount": "交易金额（数字）",
  "currency": "币种",
  "direction": "交易方向（买入/卖出）",
  "settlement_date": "结算日期",
  "trade_date": "交易日期"
}

注意事项：
1. 如果某个字段无法从描述中识别，请填 null
2. 期限需要转换为年数（如：3个月=0.25，6个月=0.5）
3. 只输出JSON，不要输出任何解释性文字
4. 不要进行合规判断，只提取事实信息

业务描述：{business_description}"""

    def _parse_market_making(self, business_description: str) -> Dict[str, Any]:
        text = business_description.strip()
        text = text.replace("做市：", "").strip()
        tokens = re.split(r"\s+", text)
        tenor_years = None
        bond_code = None
        bond_name = None
        yield_pct = None
        amount = None
        settlement = None
        from_party = None
        to_party = None
        recipient = None
        for i, t in enumerate(tokens):
            if t.endswith("Y"):
                try:
                    tenor_years = float(t[:-1])
                except Exception:
                    pass
            is_bond_code = False
            if re.fullmatch(r"\d{6,}", t) and bond_code is None:
                bond_code = t
                is_bond_code = True
            if ("债" in t or "国际" in t) and bond_name is None:
                bond_name = t.replace("【代码】", "")
            if not is_bond_code and t.replace(".", "", 1).isdigit():
                try:
                    v = float(t)
                    if yield_pct is None and v <= 100:
                        yield_pct = v
                    elif amount is None and v > 1000:
                        amount = int(v)
                except Exception:
                    pass
            if re.match(r"\d{2}/\d{2}\+\d+", t):
                settlement = t
            if t == "出给":
                if i + 1 < len(tokens):
                    to_party = tokens[i + 1]
                if i - 1 >= 0:
                    from_party = tokens[i - 1]
            if t == "发":
                if i + 1 < len(tokens):
                    recipient = tokens[i + 1]
        subject = None
        try:
            map_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "bonds", "subjects.csv")
            with open(map_path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if bond_name and row.get("bond_name") == bond_name:
                        subject = row.get("subject_name")
                        break
        except Exception:
            subject = None
        return {
            "domain": "bond_market_making",
            "business_type": "做市",
            "counterparty_type": None,
            "tenor_years": tenor_years,
            "bond_code": bond_code,
            "bond_name": bond_name,
            "yield_pct": yield_pct,
            "amount": amount,
            "settlement": settlement,
            "from_party": from_party,
            "to_party": to_party,
            "recipient": recipient,
            "subject": subject,
        }

    def extract(self, business_description: str) -> Dict[str, Any]:
        if business_description.strip().startswith("做市"):
            return self._parse_market_making(business_description)
        prompt = self.prompt_template.replace("{business_description}", business_description)
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "你是一个专业的金融业务事实抽取助手，只负责提取结构化信息，不进行合规判断。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=1000
            )
            content = response.choices[0].message.content.strip()
            content = content.replace("```json", "").replace("```", "").strip()
            facts = json.loads(content)
            required_fields = ["business_type", "counterparty_type", "tenor_years", "amount", "currency", "direction", "settlement_date", "trade_date"]
            for field in required_fields:
                if field not in facts:
                    facts[field] = None
            if facts.get("tenor_years") is not None:
                try:
                    facts["tenor_years"] = float(facts["tenor_years"])
                except (ValueError, TypeError):
                    facts["tenor_years"] = None
            return facts
        except json.JSONDecodeError as e:
            return self._get_default_facts()
        except Exception:
            return self._get_default_facts()

    def _get_default_facts(self) -> Dict[str, Any]:
        return {
            "business_type": None,
            "counterparty_type": None,
            "tenor_years": None,
            "amount": None,
            "currency": None,
            "direction": None,
            "settlement_date": None,
            "trade_date": None
        }
