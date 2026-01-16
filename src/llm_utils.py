from openai import OpenAI
import os

def get_openai_client(provider: str, api_key: str, base_url: str = None) -> OpenAI:
    """
    Factory function to get an OpenAI-compatible client for different providers.
    """
    if not api_key:
        raise ValueError(f"API Key is required for provider {provider}")

    if not base_url:
        if provider == "zhipu":
            base_url = "https://open.bigmodel.cn/api/paas/v4"
        elif provider == "aliyun":
            base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"
        elif provider == "deepseek":
            base_url = "https://api.deepseek.com"
        elif provider == "bytedance":
            base_url = "https://ark.cn-beijing.volces.com/api/v3"
        else:
            # Default to Zhipu if unknown or standard OpenAI
            base_url = "https://open.bigmodel.cn/api/paas/v4"

    return OpenAI(api_key=api_key, base_url=base_url, timeout=60.0, max_retries=2)
