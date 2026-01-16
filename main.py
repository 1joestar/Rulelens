import os
from typing import List

from src.agent import ComplianceAgent


def run_demo(agent: ComplianceAgent, descriptions: List[str]):
    for i, desc in enumerate(descriptions, start=1):
        print(f"\n=== 案例 {i} ===")
        print(f"业务描述：{desc}")
        result = agent.run(desc)
        print("抽取事实：", result["facts"])
        print("判断结果：", result["judgement"])
        print("命中规则：", [r["rule_id"] for r in result["rules"]])
        print("合规说明：", result["explanation"])


if __name__ == "__main__":
    api_key = os.getenv("ZHIPUAI_API_KEY")
    if not api_key:
        print("未检测到 ZHIPUAI_API_KEY 环境变量。请先设置，以调用GLM-4.7模型。")
        print("例如：$env:ZHIPUAI_API_KEY=\"<your_key>\"")

    agent = ComplianceAgent(api_key=api_key, model="glm-4-7")

    demos = [
        "与一家银行进行一笔外汇衍生品交易，期限为6个月，金额100万美元，结算日期为2026-03-01。",
        "与一家券商进行一笔外汇衍生品交易，期限为12个月，金额200万美元，结算日期为2026-06-01。",
        "与一家企业进行利率互换交易，金额500万人民币，未提供期限信息。",
    ]
    run_demo(agent, demos)

