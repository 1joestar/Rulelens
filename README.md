# 规鉴 RuleLens — 金融合规核验引擎（规则驱动 × 知识检索 × 说明生成）

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](#) [![Streamlit](https://img.shields.io/badge/Frontend-Streamlit-brightgreen)](#) [![OpenAI-Compatible](https://img.shields.io/badge/LLM-OpenAI%20Compatible-orange)](#)

仓库建议
- 仓库名：rulelens
- 标语：规则驱动 + 知识检索的金融合规核验引擎
- Topics：compliance, finance, rule-engine, rag, streamlit, agent, llm, knowledge-base, csv-rules

本项目实现“感知—推理—行动”的合规核验智能体闭环，现已支持多厂商模型接入与知识库管理。

## 一、核心功能
1. **多模型支持**：支持智谱 AI、阿里云 (Qwen)、DeepSeek、字节跳动 (Volcengine) 等主流国产大模型。
2. **感知模块**：自动抽取非结构化业务描述中的关键事实（期限、金额、对手方等）。
3. **推理模块**：基于规则库（CSV）进行纯逻辑判断，确保结果可解释、可复现。
4. **行动模块**：生成合规解释报告，提供具体的违规条款引用。
5. **知识库管理**：支持前端按领域上传、删除、预览制度文件，并在核验时检索原文片段（txt/csv）。

## 二、环境与依赖
- Python 3.11+
- 核心依赖：`openai`, `streamlit`, `pandas`

### 1. 创建虚拟环境（推荐：venv）
在项目根目录执行：

```powershell
python -m venv .venv_compliance_agent
.\.venv_compliance_agent\Scripts\Activate.ps1
python -m pip install -U pip
```

### 2. 使用 Anaconda/Miniconda 创建环境（可选）
在项目根目录执行：

```powershell
conda create -n compliance_agent python=3.11 -y
conda activate compliance_agent
python -m pip install -U pip
```

如果提示找不到 conda 命令，请先执行一次（仅首次需要）：

```powershell
conda init powershell
```

然后关闭并重新打开 PowerShell。

### 3. 安装依赖
```powershell
pip install -r compliance_agent/requirements.txt
```

## 三、快速开始（本地前端）

推荐使用 Streamlit 前端进行交互。

### 1. 启动服务
在项目根目录下执行：
```powershell
python -m streamlit run compliance_agent/app.py
```
浏览器访问 `http://localhost:8501`。

### 2. 配置模型厂商（Sidebar）
在左侧边栏「⚙️ 配置」区域：
1. **选择模型厂商**：
   - **智谱 AI**：默认 `glm-4-plus`
   - **阿里云**：默认 `qwen-max`
   - **DeepSeek**：默认 `deepseek-chat`
   - **字节跳动**：默认 `doubao-pro-32k`
2. **输入 API Key**：
   - 根据选择的厂商输入对应的 API Key。
   - 也可提前配置环境变量（可选）：
     - 智谱：`ZHIPUAI_API_KEY`
     - 阿里：`DASHSCOPE_API_KEY`
     - DeepSeek：`DEEPSEEK_API_KEY`
     - 字节（火山）：`VOLCENGINE_API_KEY`
3. **选择/输入模型**：
   - 可从下拉框选择预设模型。
   - **字节跳动/火山引擎用户注意**：通常需要勾选「手动输入模型名称」，并填入具体的 **Endpoint ID** (如 `ep-20240604-xxxxx`)。
4. 点击 **"初始化/重置 Agent"** 按钮确认配置。

### 3. 运行合规核验
1. 在主界面「合规核验」标签页，输入业务描述（或选择示例）。
2. 点击 **"🚀 开始合规核验"**。
3. 查看结构化事实、核验结果及合规说明书。

## 四、如何撰写“业务描述”（用户提示词）进行合规查询

系统会先用模型把你的业务描述抽取成结构化事实，再用规则库做确定性判断。因此，业务描述越“可抽取”，结果越稳定。

### 通用写法（推荐模板）

把关键字段尽量写全（缺失会导致“无法判断”或命中错误规则）：
- 业务领域/品种：外汇衍生品 / 利率互换 / 债券做市
- 对手方类型：银行 / 券商 / 企业（尽量用这三个词之一）
- 期限：6个月 / 1年 / 18个月（系统会换算成年）
- 金额：数值 + 币种（USD/CNY 等）
- 交易方向：买入/卖出（如适用）
- 交易日/结算日：YYYY-MM-DD（如有）

### 外汇衍生品示例

```
外汇衍生品：与一家银行开展外汇衍生品交易，期限6个月，金额100万美元，结算日期2026-03-01。
```

### 利率互换示例

```
利率互换：与一家企业开展利率互换交易，期限3年，金额500万人民币，交易日期2026-01-08。
```

### 债券做市示例（推荐固定格式）

做市场景建议使用固定格式，包含“出给/发”等关键字，便于稳定解析：

```
做市： 8.90Y  2471218  24江苏债37  1.955  5000  01/08+1  山西证券  出给  平安银行  发  长沙银行刘森涛
```

如果你在前端选择了“债券做市”领域，即便未加“做市：”前缀，系统也会自动补齐后再进行解析。

## 五、制度知识库管理

本项目支持管理合规制度文件，便于后续扩展 RAG（检索增强生成）功能。

### 操作指引
1. 切换到主界面 **"📚 制度知识库管理"** 标签页。
2. 在“选择知识库领域”下拉框中选择领域（外汇衍生品/利率互换/债券做市）。上传、预览、删除都只作用于该领域目录。
3. **上传文件**：
   - 点击 "Browse files" 按钮。
   - 支持格式：`txt`, `pdf`, `docx`, `csv`。
   - 支持多文件批量上传。
4. **检索文件**：
   - 在「搜索文件（按文件名关键字过滤）」输入框中输入关键字。
   - 下方表格会实时按文件名进行过滤，只展示匹配的制度文件。
5. **查看已上传文件**：
   - 表格中展示该领域目录下的所有文件信息（文件名、大小、修改时间戳）。
   - 当前版本仅对 `txt/csv` 建索引并用于检索与预览；`pdf/docx` 会被保存，但不会参与检索。
6. **删除文件**：
   - 在「选择要删除的文件」多选框中勾选需要删除的文件名。
   - 点击「删除选中文件」按钮，即可批量删除对应的文件。
   - 删除成功和失败的文件会分别在界面中提示。

### 内置示例制度文件

- 已按领域内置示例制度文件：
  - `data/knowledge_base/forex_derivatives/demo_外汇衍生品合规制度_示例.txt`
  - `data/knowledge_base/interest_swaps/demo_利率互换合规制度_示例.txt`
  - `data/knowledge_base/bond_market_making/demo_衍生品合规制度_示例.txt`
- 核验时会基于命中规则的 `regulation_ref` 去对应领域知识库检索，并在右侧「📚 制度原文参考」展示匹配片段（txt/csv）。

### 分区机制说明

- 领域：`forex_derivatives`（外汇衍生品）、`interest_swaps`（利率互换）、`bond_market_making`（债券做市）
- 规则分区：将各领域规则维护在 `data/rules/{domain}.csv`
- 知识库分区：各领域制度文件放在 `data/knowledge_base/{domain}/`
- 做市专用数据：
  - `data/whitelists/bond_market_making_trading.csv`
  - `data/whitelists/bond_market_making_subject.csv`
  - `data/bonds/subjects.csv`
- 前端：左侧可选择“业务领域（默认自动识别）”
- 新增领域步骤：创建规则CSV、知识库目录与必要的白名单/映射，并在前端选择该领域或依赖自动识别。

### 做市场景示例

1）合规并审批提示：

```
做市： 8.90Y  2471218  24江苏债37  1.955  5000  01/08+1  山西证券  出给  平安银行  发  长沙银行刘森涛
```

预期：对手在交易白名单、主体在代投代缴白名单，审批流为“风控 - 副总”。

2）主体不在白名单：

```
做市： 8.90Y  【代码】25厦门国际01  收益率%  5000  01/08+1  山西证券  出给  平安银行  发  长沙银行刘森涛
```

预期：对手在交易白名单，但主体不在代投代缴白名单，“不可录入资金交易系统”。

## 六、规则库管理（按领域编辑）

在左侧边栏「制度规则管理」：
- 先选择“规则领域”
- 在表格中编辑规则（新增/修改/删除）
- 点击“保存规则变更”
- 保存后点击“初始化/重置 Agent”让规则重新加载

规则字段说明（CSV 表头）：
- `rule_id`：规则编号
- `business_type`：业务品种（如：外汇衍生品/利率互换/做市）
- `counterparty_type`：对手方类型（银行/券商/企业/任意）
- `max_tenor_years`：最大期限（年，可为空）
- `approval_allowed`：是否允许审批（True/False）
- `regulation_ref`：制度引用（用于结果解释与知识库检索）
- `risk_level`：风险等级（低/中/高）

## 七、项目结构
- `compliance_agent/app.py`: Streamlit 前端入口
- `compliance_agent/src/`: 核心源码
  - `agent.py`: Agent 主控逻辑
  - `extractor.py`: 事实抽取 (LLM)
  - `checker.py`: 规则推理 (Rule-based)
  - `explainer.py`: 结果解释 (LLM)
  - `llm_utils.py`: 多厂商 LLM 客户端工厂 (OpenAI Compatible)
- `compliance_agent/data/`:
  - `rules/{domain}.csv`: 分域规则库（forex_derivatives、interest_swaps、bond_market_making）
  - `knowledge_base/{domain}/`: 分域制度知识库目录
  - `whitelists/`: 分域白名单（做市域包含交易白名单与代投代缴白名单）
  - `bonds/subjects.csv`: 做市域标的券到授信主体映射

## 八、常见问题
- **ByteDance/Doubao 调用失败**：请确认填入的是 **Endpoint ID** 而不是模型名称。
- **Streamlit 报错 No module named...**：请确保在正确的虚拟环境中运行（参见 `requirements.txt`）。
- **输出说明书时页面白屏/卡死**：通常是浏览器渲染超长文本或网络请求长时间阻塞导致。处理方式：
  - 升级依赖：`pip install -U streamlit openai`
  - 尝试减少制度原文与说明书长度（或使用最新版本前端内置的截断与下载功能）
  - 查看启动 Streamlit 的终端窗口是否有报错堆栈（最有用）
  - 在浏览器按 F12 打开控制台，查看是否有前端报错
- “说明生成失败”或抽取为空
  - 检查网络与 API Key 环境变量是否正确
  - 模型返回非标准 JSON 时可能导致抽取为空（已做基础容错）
  - 可在 `extractor.py` 增强解析容错与兜底（关键词识别）
- 无法判断
  - 多为规则库无匹配导致；请在左侧选择对应领域并补充/调整规则

## 九、安全与合规原则
- 模型不参与合规裁决；裁决逻辑由规则模块决定
- 所有输出需能指向具体制度条款（`regulation_ref`）
- 仅处理 Demo 级场景与少量高风险规则

## 十、演示建议
- 准备 3 条固定输入：
  - 合规案例（如：银行/外汇衍生品/6个月）
  - 明确违规案例（如：券商/外汇衍生品/12个月）
  - 无法判断案例（如：企业/利率互换/缺失期限）
