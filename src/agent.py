from typing import Dict, Any, List

from .extractor import BusinessFactExtractor
from .checker import ComplianceChecker, ComplianceResult
from .explainer import ComplianceExplainer


class ComplianceAgent:
    def __init__(self, api_key: str = None, model: str = "glm-4-plus", provider: str = "zhipu", base_url: str = None, rules_file: str = None):
        self.extractor = BusinessFactExtractor(api_key=api_key, model=model, provider=provider, base_url=base_url)
        self.checker = ComplianceChecker(rules_file=rules_file)
        self.explainer = ComplianceExplainer(api_key=api_key, model=model, provider=provider, base_url=base_url)

    def run(self, business_description: str) -> Dict[str, Any]:
        facts = self.extractor.extract(business_description)
        result_obj: ComplianceResult = self.checker.check(facts)
        applicable = self.checker.get_applicable_rules(facts)

        result_dict = {
            "is_compliant": result_obj.is_compliant,
            "can_judge": result_obj.can_judge,
            "violated_rules": result_obj.violated_rules,
            "matched_rules": result_obj.matched_rules,
            "reason": result_obj.reason,
        }
        explanation = self.explainer.explain(result_dict, applicable)
        return {
            "facts": facts,
            "judgement": result_dict,
            "rules": applicable,
            "explanation": explanation,
        }

