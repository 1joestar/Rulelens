import streamlit as st
import os
import pandas as pd
import traceback
from src.extractor import BusinessFactExtractor
from src.checker import ComplianceChecker
from src.explainer import ComplianceExplainer
from src.knowledge_base import KnowledgeBaseRetriever
from src.config_utils import load_config, update_nested_config, update_config_value

# Set page config first
st.set_page_config(
    page_title="合规核验 Agent",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

DOMAIN_OPTIONS = {
    "外汇衍生品": "forex_derivatives",
    "利率互换": "interest_swaps",
    "债券做市": "bond_market_making",
}

# Cache resource
@st.cache_resource
def get_retriever(kb_dir: str):
    return KnowledgeBaseRetriever(kb_dir)

def _rules_path(domain: str) -> str:
    return os.path.join(os.path.dirname(__file__), "data", "rules", f"{domain}.csv")

def load_rules(domain: str):
    try:
        rules_path = _rules_path(domain)
        return pd.read_csv(rules_path)
    except Exception as e:
        st.error(f"无法加载规则文件: {e}")
        return pd.DataFrame()

def save_rules(domain: str, df: pd.DataFrame):
    try:
        rules_path = _rules_path(domain)
        df.to_csv(rules_path, index=False)
        st.success("规则已保存！")
    except Exception as e:
        st.error(f"保存规则失败: {e}")

def _dedup_kb_root_files(kb_root: str):
    domain_dirs = []
    for _, domain in DOMAIN_OPTIONS.items():
        d = os.path.join(kb_root, domain)
        if os.path.isdir(d):
            domain_dirs.append(d)

    if not domain_dirs:
        return

    for name in os.listdir(kb_root):
        root_path = os.path.join(kb_root, name)
        if not os.path.isfile(root_path):
            continue
        for d in domain_dirs:
            if os.path.exists(os.path.join(d, name)):
                try:
                    os.remove(root_path)
                except Exception:
                    pass
                break

def _read_text_preview(path: str, max_chars: int = 20000) -> str:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read(max_chars)

def main():
    try:
        # Load Config
        config = load_config()
        
        # Initialize session state
        if "extractor" not in st.session_state:
            st.session_state.extractor = None
        if "checker" not in st.session_state:
            st.session_state.checker = None
        if "explainer" not in st.session_state:
            st.session_state.explainer = None
        if "agent_initialized" not in st.session_state:
            st.session_state.agent_initialized = False
        if "kb_dedup_done" not in st.session_state:
            st.session_state.kb_dedup_done = False

        # Sidebar Configuration
        with st.sidebar:
            st.title("⚙️ 配置")
            
            # 1. Vendor Selection
            st.subheader("1. 模型厂商配置")
            provider_options = {
                "智谱AI (ZhipuAI)": "zhipu",
                "阿里云 (Aliyun)": "aliyun",
                "深度求索 (DeepSeek)": "deepseek",
                "字节跳动 (ByteDance/Volcengine)": "bytedance"
            }
            
            # Get default provider from config
            default_provider_key = config.get("selected_provider", "zhipu")
            # Reverse lookup for label
            default_index = 0
            keys = list(provider_options.values())
            if default_provider_key in keys:
                default_index = keys.index(default_provider_key)
                
            selected_provider_label = st.selectbox("选择模型厂商", list(provider_options.keys()), index=default_index)
            selected_provider = provider_options[selected_provider_label]
            
            # Update config if changed
            if selected_provider != default_provider_key:
                update_config_value("selected_provider", selected_provider)

            # 2. API Key Configuration
            env_vars = {
                "zhipu": "ZHIPUAI_API_KEY",
                "aliyun": "DASHSCOPE_API_KEY",
                "deepseek": "DEEPSEEK_API_KEY",
                "bytedance": "VOLCENGINE_API_KEY"
            }
            current_env_var = env_vars[selected_provider]
            
            # Load API Key from Config first, then Env
            config_api_keys = config.get("api_keys", {})
            saved_api_key = config_api_keys.get(selected_provider, "")
            default_api_key = saved_api_key if saved_api_key else os.getenv(current_env_var, "")
            
            api_key = st.text_input(
                f"输入 {selected_provider_label.split('(')[0]} API Key",
                value=default_api_key,
                type="password",
                help=f"对应环境变量: {current_env_var}。输入后将自动保存到本地配置。"
            )
            
            if api_key:
                os.environ[current_env_var] = api_key
                # Save to config if changed
                if api_key != saved_api_key:
                    update_nested_config("api_keys", selected_provider, api_key)
            else:
                st.warning(f"请设置 API Key 以继续")

            # 3. Model Selection
            st.markdown("### 选择或输入模型")
            model_options = {
                "zhipu": ["glm-4-plus", "glm-4-air", "glm-4-flash", "glm-4-0520"],
                "aliyun": ["qwen-max", "qwen-plus", "qwen-turbo", "qwen-long"],
                "deepseek": ["deepseek-chat", "deepseek-coder"],
                "bytedance": ["doubao-pro-32k", "doubao-lite-32k"]
            }
            
            default_models = model_options.get(selected_provider, [])
            
            # Load saved model from config
            config_models = config.get("models", {})
            saved_model = config_models.get(selected_provider, "")
            
            help_text = "选择预设模型"
            if selected_provider == "bytedance":
                help_text = "注意：火山引擎通常需输入具体的 Endpoint ID (如 ep-2024...)"
                
            use_custom_model = st.checkbox("手动输入模型名称 / Endpoint ID", value=(selected_provider == "bytedance"))
            
            if use_custom_model:
                model_val = saved_model if saved_model else (default_models[0] if default_models else "")
                model_name = st.text_input("请输入模型名称或 Endpoint ID", value=model_val)
            else:
                try:
                    default_idx = default_models.index(saved_model) if saved_model in default_models else 0
                except ValueError:
                    default_idx = 0
                model_name = st.selectbox("选择模型", default_models, index=default_idx, help=help_text)

            # Save model if changed
            if model_name and model_name != saved_model:
                update_nested_config("models", selected_provider, model_name)

            # Init Agent Button
            if st.button("初始化/重置 Agent", type="primary"):
                if not api_key:
                    st.error("请先输入 API Key")
                else:
                    try:
                        st.session_state.extractor = BusinessFactExtractor(
                            api_key=api_key, 
                            model=model_name, 
                            provider=selected_provider
                        )
                        st.session_state.checker = ComplianceChecker()
                        st.session_state.explainer = ComplianceExplainer(
                            api_key=api_key, 
                            model=model_name, 
                            provider=selected_provider
                        )
                        st.session_state.agent_initialized = True
                        st.success(f"Agent 已初始化\n\n厂商: {selected_provider}\n模型: {model_name}")
                    except Exception as e:
                        st.error(f"初始化失败: {e}")
                    
            st.divider()
            
            # Rules Management
            st.subheader("2. 制度规则管理")
            rules_domain_label = st.selectbox("选择规则领域", list(DOMAIN_OPTIONS.keys()), index=0)
            rules_domain = DOMAIN_OPTIONS[rules_domain_label]
            rules_df = load_rules(rules_domain)
            if not rules_df.empty:
                with st.expander("查看/编辑规则库", expanded=False):
                    edited_rules = st.data_editor(rules_df, num_rows="dynamic", key=f"rules_editor_{rules_domain}")
                    if st.button("保存规则变更", key=f"rules_save_{rules_domain}"):
                        save_rules(rules_domain, edited_rules)
                        if st.session_state.checker:
                            st.session_state.checker = ComplianceChecker()
                        st.info("规则已更新并生效。")

        # Main Interface
        st.title("🛡️ 金融业务合规核验 Agent")
        st.markdown("---")

        tab_main, tab_kb = st.tabs(["合规核验", "制度知识库管理"])

        with tab_main:
            col1, col2 = st.columns([1, 1])

            with col1:
                st.subheader("📝 业务描述输入")
                domain_label = st.selectbox("选择业务领域（默认自动识别）", ["自动识别", "外汇衍生品", "利率互换", "债券做市"], index=0)
                business_desc = st.text_area(
                    "请输入自然语言业务描述",
                    height=200,
                    placeholder="例如：与一家银行进行一笔外汇衍生品交易，期限为6个月，金额100万美元，结算日期为2026-03-01。",
                    value="与一家银行进行一笔外汇衍生品交易，期限为6个月，金额100万美元，结算日期为2026-03-01。"
                )
                
                start_check = st.button("🚀 开始合规核验", type="primary", use_container_width=True)

                st.subheader("💡 示例用例")
                example = st.selectbox(
                    "选择示例快速填入",
                    [
                        "自定义",
                        "合规示例：银行外汇衍生品（6个月）",
                        "违规示例：券商外汇衍生品（12个月）",
                        "无法判断：缺失期限信息",
                        "做市案例1：24江苏债37（合规并审批提示）",
                        "做市案例2：25厦门国际01（主体不在白名单）"
                    ]
                )
                
                if example == "合规示例：银行外汇衍生品（6个月）":
                    st.info("提示：请手动复制以下内容到输入框\n\n与一家银行进行一笔外汇衍生品交易，期限为6个月，金额100万美元，结算日期为2026-03-01。")
                elif example == "违规示例：券商外汇衍生品（12个月）":
                    st.info("提示：请手动复制以下内容到输入框\n\n与一家券商进行一笔外汇衍生品交易，期限为12个月，金额200万美元，结算日期为2026-06-01。")
                elif example == "无法判断：缺失期限信息":
                    st.info("提示：请手动复制以下内容到输入框\n\n与一家企业进行利率互换交易，金额500万人民币，未提供期限信息。")
                elif example == "做市案例1：24江苏债37（合规并审批提示）":
                    st.info("提示：请手动复制以下内容到输入框\n\n做市： 8.90Y   2471218  24江苏债37  1.955   5000   01/08+1    山西证券    出给  平安银行 发  长沙银行刘森涛")
                elif example == "做市案例2：25厦门国际01（主体不在白名单）":
                    st.info("提示：请手动复制以下内容到输入框\n\n做市： 8.90Y   【代码】25厦门国际01  收益率%   5000   01/08+1    山西证券    出给  平安银行 发  长沙银行刘森涛")

            with col2:
                st.subheader("🔍 核验结果")
                
                if start_check:
                    if not api_key:
                        st.error("请先在左侧配置 API Key")
                    elif not business_desc:
                        st.warning("请输入业务描述")
                    else:
                        # 自动初始化兜底
                        if not st.session_state.agent_initialized:
                            try:
                                st.session_state.extractor = BusinessFactExtractor(
                                    api_key=api_key, 
                                    model=model_name, 
                                    provider=selected_provider
                                )
                                st.session_state.checker = ComplianceChecker()
                                st.session_state.explainer = ComplianceExplainer(
                                    api_key=api_key, 
                                    model=model_name, 
                                    provider=selected_provider
                                )
                                st.session_state.agent_initialized = True
                            except Exception as e:
                                st.error(f"自动初始化 Agent 失败: {e}")
                                st.stop()
                        
                        with st.spinner("Agent 正在思考中..."):
                            try:
                                with st.status("正在进行感知与事实抽取...", expanded=True) as status:
                                    business_desc_for_extract = business_desc
                                    if domain_label == "债券做市" and not business_desc_for_extract.strip().startswith("做市"):
                                        business_desc_for_extract = f"做市： {business_desc_for_extract}"
                                    facts = st.session_state.extractor.extract(business_desc_for_extract)
                                    if not facts.get("domain"):
                                        bt = facts.get("business_type")
                                        if bt == "外汇衍生品":
                                            facts["domain"] = "forex_derivatives"
                                        elif bt == "利率互换":
                                            facts["domain"] = "interest_swaps"
                                    if domain_label != "自动识别":
                                        domain_map = {"外汇衍生品": "forex_derivatives", "利率互换": "interest_swaps", "债券做市": "bond_market_making"}
                                        facts["domain"] = domain_map.get(domain_label, facts.get("domain"))
                                        if domain_label in ["外汇衍生品", "利率互换"] and not facts.get("business_type"):
                                            facts["business_type"] = domain_label
                                    st.write("抽取到的业务事实：")
                                    st.json(facts)
                                    status.update(label="感知模块完成", state="complete", expanded=False)
                                
                                with st.status("正在进行规则推理...", expanded=True) as status:
                                    check_result = st.session_state.checker.check(facts)
                                    
                                    if check_result.is_compliant:
                                        st.success("✅ 合规")
                                    elif not check_result.can_judge:
                                        st.warning("⚠️ 无法判断")
                                    else:
                                        st.error("❌ 不合规")
                                        
                                    st.write("规则匹配详情：")
                                    st.write(f"- 匹配规则ID: {check_result.matched_rules}")
                                    st.write(f"- 违规规则: {check_result.violated_rules}")
                                    status.update(label="推理模块完成", state="complete", expanded=False)
                                
                                with st.status("正在生成合规解释报告...", expanded=True) as status:
                                    applicable_rules = st.session_state.checker.get_applicable_rules(facts)

                                    kb_root = os.path.join(os.path.dirname(__file__), "data", "knowledge_base")
                                    domain = facts.get("domain")
                                    kb_dir = os.path.join(kb_root, domain) if domain else kb_root
                                    
                                    retriever = get_retriever(kb_dir)
                                    
                                    query_parts = []
                                    for r in applicable_rules:
                                        ref = r.get("regulation_ref")
                                        if ref:
                                            query_parts.append(ref)
                                    query_text = " ".join(query_parts)
                                    kb_results = retriever.search(query_text, top_k=3) if query_text else []

                                    if kb_results:
                                        st.markdown("### 📚 制度原文参考")
                                        for item in kb_results:
                                            st.markdown(f"**文件：{item['filename']}（相似度：{item['score']:.2f}）**")
                                            st.code(item["content"])

                                    explanation = st.session_state.explainer.explain(check_result, applicable_rules, kb_results)
                                    st.markdown("### 📄 合规说明书")
                                    st.markdown(explanation)
                                    status.update(label="行动模块完成", state="complete", expanded=True)
                                    
                            except Exception as e:
                                st.error(f"运行过程中发生错误: {e}")
                                st.code(traceback.format_exc())

        with tab_kb:
            st.subheader("📚 制度知识库管理")
            kb_root = os.path.join(os.path.dirname(__file__), "data", "knowledge_base")
            os.makedirs(kb_root, exist_ok=True)
            if not st.session_state.kb_dedup_done:
                _dedup_kb_root_files(kb_root)
                st.session_state.kb_dedup_done = True

            kb_domain_label = st.selectbox("选择知识库领域", [*DOMAIN_OPTIONS.keys(), "根目录（历史未分区）"], index=0)
            kb_domain = DOMAIN_OPTIONS.get(kb_domain_label)
            kb_dir = os.path.join(kb_root, kb_domain) if kb_domain else kb_root
            os.makedirs(kb_dir, exist_ok=True)

            uploaded_files = st.file_uploader(
                "上传制度文件（支持 txt / pdf / docx / csv）",
                accept_multiple_files=True,
                type=["txt", "pdf", "docx", "csv"]
            )
            if uploaded_files:
                for f in uploaded_files:
                    save_path = os.path.join(kb_dir, f.name)
                    with open(save_path, "wb") as out:
                        out.write(f.getbuffer())
                st.success("上传完成")

            files = []
            for name in os.listdir(kb_dir):
                path = os.path.join(kb_dir, name)
                if os.path.isfile(path):
                    size = os.path.getsize(path)
                    mtime = os.path.getmtime(path)
                    files.append({"文件名": name, "大小（字节）": size, "修改时间戳": mtime})

            if files:
                df_files = pd.DataFrame(files)

                search_keyword = st.text_input("搜索文件（按文件名关键字过滤）", "")
                if search_keyword:
                    df_view = df_files[df_files["文件名"].str.contains(search_keyword, case=False, na=False)]
                else:
                    df_view = df_files

                st.markdown("已上传制度文件：")
                st.table(df_view)

                selectable_names = df_view["文件名"].tolist()
                if selectable_names:
                    to_preview = st.selectbox("选择要预览的文件", [""] + selectable_names)
                    if to_preview:
                        file_path = os.path.join(kb_dir, to_preview)
                        ext = os.path.splitext(to_preview)[1].lower()
                        if ext in [".txt", ".csv"]:
                            try:
                                content = _read_text_preview(file_path)
                                st.code(content)
                            except Exception as e:
                                st.error(f"预览失败: {e}")
                        else:
                            st.info("当前仅支持预览 txt/csv。可下载后查看。")
                            try:
                                with open(file_path, "rb") as f:
                                    st.download_button("下载文件", data=f.read(), file_name=to_preview)
                            except Exception as e:
                                st.error(f"下载失败: {e}")

                    to_delete = st.multiselect("选择要删除的文件", selectable_names)
                    if to_delete and st.button("删除选中文件", key=f"kb_delete_{kb_domain or 'root'}"):
                        deleted = []
                        failed = []
                        for fname in to_delete:
                            file_path = os.path.join(kb_dir, fname)
                            try:
                                if os.path.exists(file_path):
                                    os.remove(file_path)
                                    deleted.append(fname)
                                else:
                                    failed.append(fname)
                            except Exception:
                                failed.append(fname)

                        if deleted:
                            st.success(f"已删除文件：{', '.join(deleted)}")
                        if failed:
                            st.error(f"删除失败或不存在的文件：{', '.join(failed)}")
            else:
                st.info("当前知识库中还没有上传任何制度文件。")

        st.markdown("---")
        st.caption("合规核验 Agent Demo | AI model & Streamlit")

    except Exception as e:
        st.error("程序发生严重错误 (Fatal Error)")
        st.error(f"{e}")
        st.code(traceback.format_exc())

if __name__ == "__main__":
    main()
