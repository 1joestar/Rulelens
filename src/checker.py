import csv
import os
from typing import Dict, Any, List, Tuple
from dataclasses import dataclass


@dataclass
class ComplianceResult:
    is_compliant: bool
    can_judge: bool
    violated_rules: List[str]
    matched_rules: List[str]
    reason: str


class ComplianceChecker:
    def __init__(self, rules_file: str = None, domain: str = None):
        if domain:
            rules_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "rules", f"{domain}.csv")
        if rules_file is None:
            rules_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "rules.csv")
        self.rules_file = rules_file
        self.domain = domain
        self.rules = self._load_rules()

    def set_domain(self, domain: str = None):
        self.domain = domain
        base_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "rules")
        if domain:
            self.rules_file = os.path.join(base_dir, f"{domain}.csv")
        else:
            self.rules_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "rules.csv")
        self.rules = self._load_rules()

    def _load_rules(self) -> List[Dict[str, Any]]:
        rules = []
        try:
            with open(self.rules_file, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    rule = {
                        "rule_id": row["rule_id"],
                        "business_type": row["business_type"],
                        "counterparty_type": row["counterparty_type"],
                        "max_tenor_years": float(row["max_tenor_years"]) if row["max_tenor_years"] else None,
                        "approval_allowed": row["approval_allowed"].lower() == "true",
                        "regulation_ref": row["regulation_ref"],
                        "risk_level": row["risk_level"]
                    }
                    rules.append(rule)
        except FileNotFoundError:
            rules = self._load_all_partition_rules()
            if not rules:
                rules = self._get_default_rules()
        except Exception as e:
            rules = self._load_all_partition_rules()
            if not rules:
                rules = self._get_default_rules()
        
        return rules

    def _load_all_partition_rules(self) -> List[Dict[str, Any]]:
        base_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "rules")
        if not os.path.isdir(base_dir):
            return []
        rules: List[Dict[str, Any]] = []
        for name in os.listdir(base_dir):
            if not name.lower().endswith(".csv"):
                continue
            path = os.path.join(base_dir, name)
            try:
                with open(path, "r", encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        rules.append(
                            {
                                "rule_id": row["rule_id"],
                                "business_type": row["business_type"],
                                "counterparty_type": row["counterparty_type"],
                                "max_tenor_years": float(row["max_tenor_years"]) if row["max_tenor_years"] else None,
                                "approval_allowed": row["approval_allowed"].lower() == "true",
                                "regulation_ref": row["regulation_ref"],
                                "risk_level": row["risk_level"],
                            }
                        )
            except Exception:
                continue
        return rules

    def _get_default_rules(self) -> List[Dict[str, Any]]:
        return [
            {
                "rule_id": "R001",
                "business_type": "外汇衍生品",
                "counterparty_type": "银行",
                "max_tenor_years": 1.0,
                "approval_allowed": True,
                "regulation_ref": "《外汇衍生品交易管理办法》第3条",
                "risk_level": "中"
            },
            {
                "rule_id": "R002",
                "business_type": "外汇衍生品",
                "counterparty_type": "券商",
                "max_tenor_years": 0.5,
                "approval_allowed": False,
                "regulation_ref": "《外汇衍生品交易管理办法》第5条",
                "risk_level": "高"
            },
            {
                "rule_id": "R003",
                "business_type": "利率互换",
                "counterparty_type": "银行",
                "max_tenor_years": 5.0,
                "approval_allowed": True,
                "regulation_ref": "《利率衍生品交易指引》第2条",
                "risk_level": "低"
            },
            {
                "rule_id": "R004",
                "business_type": "利率互换",
                "counterparty_type": "券商",
                "max_tenor_years": 2.0,
                "approval_allowed": True,
                "regulation_ref": "《利率衍生品交易指引》第4条",
                "risk_level": "中"
            }
        ]

    def _load_list(self, path: str, column: str) -> List[str]:
        items: List[str] = []
        try:
            with open(path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    v = row.get(column)
                    if v:
                        items.append(v)
        except Exception:
            pass
        return items

    def _check_market_making(self, facts: Dict[str, Any]) -> ComplianceResult:
        kb = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
        wl_trading = self._load_list(os.path.join(kb, "whitelists", "bond_market_making_trading.csv"), "institution_name")
        wl_subject = self._load_list(os.path.join(kb, "whitelists", "bond_market_making_subject.csv"), "subject_name")
        from_party = facts.get("from_party")
        to_party = facts.get("to_party")
        subject = facts.get("subject")
        if not from_party or not to_party or not subject:
            return ComplianceResult(
                is_compliant=False,
                can_judge=False,
                violated_rules=[],
                matched_rules=[],
                reason="做市信息不完整，无法判断"
            )
        trading_ok = (from_party in wl_trading) and (to_party in wl_trading)
        subject_ok = subject in wl_subject
        if trading_ok and subject_ok:
            return ComplianceResult(
                is_compliant=True,
                can_judge=True,
                violated_rules=[],
                matched_rules=["MK001"],
                reason="审批流为：风控 - 副总"
            )
        if not subject_ok:
            return ComplianceResult(
                is_compliant=False,
                can_judge=True,
                violated_rules=["MK002"],
                matched_rules=["MK002"],
                reason="不可录入资金交易系统"
            )
        return ComplianceResult(
            is_compliant=False,
            can_judge=True,
            violated_rules=["MK001"],
            matched_rules=["MK001"],
            reason="交易对手不在白名单"
        )

    def check(self, business_facts: Dict[str, Any]) -> ComplianceResult:
        if business_facts.get("business_type") == "做市":
            return self._check_market_making(business_facts)
        domain = business_facts.get("domain")
        if not domain:
            bt = business_facts.get("business_type")
            if bt == "外汇衍生品":
                domain = "forex_derivatives"
            elif bt == "利率互换":
                domain = "interest_swaps"
        if domain and domain != self.domain:
            self.set_domain(domain)
        if not self._can_judge(business_facts):
            return ComplianceResult(
                is_compliant=False,
                can_judge=False,
                violated_rules=[],
                matched_rules=[],
                reason="业务事实信息不完整，无法进行合规判断"
            )

        violated_rules = []
        matched_rules = []

        for rule in self.rules:
            if self._rule_matches(rule, business_facts):
                matched_rules.append(rule["rule_id"])
                
                violation = self._check_rule_violation(rule, business_facts)
                if violation:
                    violated_rules.append(violation)

        if not matched_rules:
            return ComplianceResult(
                is_compliant=False,
                can_judge=False,
                violated_rules=[],
                matched_rules=[],
                reason="未找到匹配的制度规则，无法判断"
            )

        is_compliant = len(violated_rules) == 0
        
        if is_compliant:
            reason = "业务符合所有适用的制度规则"
        else:
            reason = f"业务违反了 {len(violated_rules)} 条制度规则"

        return ComplianceResult(
            is_compliant=is_compliant,
            can_judge=True,
            violated_rules=violated_rules,
            matched_rules=matched_rules,
            reason=reason
        )

    def _can_judge(self, facts: Dict[str, Any]) -> bool:
        required_fields = ["business_type", "counterparty_type"]
        for field in required_fields:
            if not facts.get(field):
                return False
        return True

    def _rule_matches(self, rule: Dict[str, Any], facts: Dict[str, Any]) -> bool:
        if rule["business_type"] != facts.get("business_type"):
            return False
        
        if rule["counterparty_type"] not in ["任意", "*"] and rule["counterparty_type"] != facts.get("counterparty_type"):
            return False
        
        return True

    def _check_rule_violation(self, rule: Dict[str, Any], facts: Dict[str, Any]) -> str:
        tenor = facts.get("tenor_years")
        
        if tenor is not None and rule["max_tenor_years"] is not None:
            if tenor > rule["max_tenor_years"]:
                return f"{rule['rule_id']}: 期限 {tenor} 年超过最大允许期限 {rule['max_tenor_years']} 年，违反 {rule['regulation_ref']}"
        
        return None

    def get_applicable_rules(self, business_facts: Dict[str, Any]) -> List[Dict[str, Any]]:
        if business_facts.get("business_type") == "做市":
            self.set_domain("bond_market_making")
            return [r for r in self.rules if r.get("business_type") == "做市"]
        applicable = []
        for rule in self.rules:
            if self._rule_matches(rule, business_facts):
                applicable.append(rule)
        return applicable
