# 技术架构总结文档

## 1. 项目概述
本项目是一个基于“感知—推理—行动”范式的合规核验智能体（Agent）。它结合了大型语言模型（LLM）的非结构化数据处理能力和规则引擎的确定性逻辑判断能力，旨在解决金融业务（如外汇衍生品、利率互换、债券做市）中的合规检查问题。系统支持多厂商模型接入，并集成了检索增强生成（RAG）技术以引用制度原文。

## 2. 系统架构分层

系统采用典型的分层架构设计，下图展示了各层级组件及其交互关系：

```mermaid
graph TD
    User[用户 (User)] --> |交互/输入| UI[表现层: Streamlit App]
    
    subgraph Presentation [表现层 (Presentation Layer)]
        UI
    end

    subgraph Logic [业务逻辑层 (Business Logic Layer)]
        Extractor[感知模块: Extractor]
        Checker[推理模块: Checker]
        Retriever[检索模块: Retriever]
        Explainer[行动模块: Explainer]
    end

    subgraph Data [数据层 (Data Layer)]
        Rules[(规则库 CSV)]
        KB[(制度知识库 Files)]
        WhiteLists[(白名单/映射表)]
    end

    subgraph Infra [基础设施层 (Infrastructure Layer)]
        LLM_Utils[LLM 适配工厂]
        Config[配置管理]
    end

    subgraph External [外部服务 (External Services)]
        LLM_API[大模型 API<br/>(智谱/阿里/DeepSeek/字节)]
    end

    %% Data Flow Interactions
    UI --> |1. 业务描述| Extractor
    UI --> |配置| Config
    
    Extractor --> |调用| LLM_Utils
    Explainer --> |调用| LLM_Utils
    LLM_Utils --> |API 请求| LLM_API
    
    Extractor --> |2. 结构化事实| Checker
    
    Checker --> |读取| Rules
    Checker --> |读取| WhiteLists
    Checker --> |3. 核验结果 & 规则引用| Retriever
    
    Retriever --> |读取| KB
    Retriever --> |4. 制度原文| Explainer
    
    Checker --> |核验结果| Explainer
    Explainer --> |5. 合规报告| UI
```

### 2.1 表现层 (Presentation Layer)
- **技术栈**: Streamlit
- **入口文件**: `compliance_agent/app.py`
- **功能**:
    - 提供交互式 Web 界面。
    - 负责用户输入（业务描述）、配置管理（模型厂商、API Key、规则编辑）。
    - 展示核验结果、合规报告和知识库管理界面。
    - 维护 Session State (`extractor`, `checker`, `explainer`) 以保持组件状态。

### 2.2 业务逻辑层 (Business Logic Layer)
核心逻辑位于 `compliance_agent/src/` 目录下，遵循模块化设计：

1.  **感知模块 (Perception) - `extractor.py`**
    -   **类**: `BusinessFactExtractor`
    -   **职责**: 利用 LLM 将自然语言形式的业务描述转化为结构化的 JSON 事实数据。
    -   **依赖**: `llm_utils` 获取模型客户端。

2.  **推理模块 (Reasoning) - `checker.py`**
    -   **类**: `ComplianceChecker`
    -   **职责**: 基于预定义的规则库（Pandas DataFrame），对结构化事实进行确定性逻辑判断。
    -   **特点**: 纯逻辑判断，不依赖 LLM，确保结果的可解释性和稳定性。输出包括合规状态、匹配规则和违规规则。

3.  **行动/解释模块 (Action) - `explainer.py`**
    -   **类**: `ComplianceExplainer`
    -   **职责**: 结合推理结果、匹配的规则和检索到的制度原文，调用 LLM 生成自然语言的合规说明书。

4.  **知识库检索模块 (RAG) - `knowledge_base.py`**
    -   **类**: `KnowledgeBaseRetriever`
    -   **职责**: 基于规则引用 (`regulation_ref`) 或关键词，在本地知识库中检索相关制度文件片段。

### 2.3 数据层 (Data Layer)
数据存储在 `compliance_agent/data/` 目录下，主要包括：
-   **规则库**: `rules/{domain}.csv`。结构化存储各业务领域的合规规则。
-   **知识库**: `knowledge_base/{domain}/`。存储非结构化的制度文件（TXT, PDF, CSV 等）。
-   **白名单/映射表**: `whitelists/` 和 `bonds/`。用于特定场景（如债券做市）的实体校验。

### 2.4 基础设施层 (Infrastructure Layer)
-   **LLM 适配层**: `src/llm_utils.py`。通过工厂模式封装了不同厂商（OpenAI, 智谱, 阿里, DeepSeek, 字节）的 API 调用，统一接口为 OpenAI 兼容格式。
-   **配置管理**: `src/config_utils.py`。管理 `config.json`，实现配置的持久化。

## 3. 核心工作流 (Data Flow)

1.  **初始化**: 用户在前端配置模型厂商和 API Key，系统通过 `llm_utils` 初始化 `Extractor` 和 `Explainer` 实例，并加载 CSV 规则到 `Checker`。
2.  **输入**: 用户输入一段业务描述文本。
3.  **抽取 (Extract)**: `Extractor` 调用 LLM，根据 Prompt 将文本转换为结构化 JSON（包含业务类型、期限、金额、对手方等）。
4.  **核验 (Check)**: `Checker` 遍历对应领域的规则表，比对 JSON 中的字段，判断是否合规。
5.  **检索 (Retrieve)**: 根据命中规则的 `regulation_ref` 字段，`Retriever` 从知识库中查找对应的制度原文。
6.  **生成 (Explain)**: `Explainer` 将核验结果、规则详情、制度原文组装成 Prompt，调用 LLM 生成最终的合规分析报告。
7.  **展示**: 前端展示结构化事实、核验结论（红/绿灯）、违规详情及合规报告。

## 4. 项目目录结构说明

```text
compliance_agent/
├── app.py                # Streamlit 前端主程序
├── config.json           # 用户配置文件
├── main.py               # 另一种入口（可能是 CLI 或备用）
├── requirements.txt      # 项目依赖
├── src/                  # 核心源代码
│   ├── agent.py          # Agent 主控逻辑（如果存在）
│   ├── checker.py        # 规则核验引擎
│   ├── config_utils.py   # 配置工具
│   ├── explainer.py      # 解释生成器
│   ├── extractor.py      # 事实抽取器
│   ├── knowledge_base.py # 知识库检索
│   └── llm_utils.py      # LLM 客户端工厂
├── data/                 # 数据存储
│   ├── rules/            # CSV 规则文件
│   ├── knowledge_base/   # 制度文档
│   └── whitelists/       # 白名单数据
└── prompts/              # LLM 提示词模板
```

## 5. 关键技术点

-   **混合智能 (Hybrid Intelligence)**: 结合 LLM 的语义理解能力（抽取、生成）和规则引擎的精确逻辑能力（核验），避免了 LLM 在数值和逻辑判断上的幻觉问题。
-   **多模型适配 (Multi-Provider Adapter)**: 使用 OpenAI 兼容接口标准，灵活适配国内主流大模型。
-   **检索增强 (RAG)**: 在生成解释时引入真实的制度文档片段，提高了回答的权威性和准确性。
-   **可配置化**: 规则和知识库均通过文件管理，前端提供可视化编辑接口，无需修改代码即可调整业务逻辑。

---
*本文档由 Agent 自动生成，基于项目当前代码结构分析。*
