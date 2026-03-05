
# 🚀 HireMe-Agent: 基于 LLM 与人机协同的个性化求职智能体

## 📖 项目简介

**HireMe-Agent** 是一个为解决“海投简历效率低、JD（职位描述）解析繁琐、技能错配率高”而诞生的全自动化求职分析工具。
针对各大招聘网站（如 Boss直聘、智联招聘等）日益严苛的反爬虫机制（WAF、WebDriver 探针、动态 DOM 劫持），本项目主动抛弃传统硬编码爬虫，创新性地采用 **人机协同 (Human-in-the-Loop, HITL)** 架构。结合个人简历大模型多维交叉比对，为求职者提供“所见即所得”的零风控数据采集与深度面试策略分析。

## ✨ 核心特性

* 🛡️ **0 风控人机协同采集**：通过自研 Chrome 浏览器插件运行于真实用户态，彻底免疫“自动化测试软件”拦截，零封号风险。
* 🕸️ **全网招聘平台通杀**：内置**LLM-Native 多级降维萃取引擎**。针对复杂前端（如智联校园 CSP 防注入、左右分栏视图），支持从精确 DOM 匹配无缝降级为“全量文本生吞 + AI 萃取”，通杀全网一切招聘网页。
* 🗂️ **冷热数据隔离与防超载**：系统划分为数据接收端（热池）与大脑分析端。内置熔断机制（防 Token 溢出），分析后的数据自动流入历史档案库 (`history_jobs.json`) 永久保存。
* 🧠 **深度思维链 (CoT) 匹配**：基于 MCP 协议调用大模型，结合个人简历（端侧部署、SLAM、MARL 等背景），自动输出岗位匹配度、避坑预警及定制化面试策略。
* 📱 **移动端实时推送**：集成 WxPusher，大模型深度分析战报秒推微信。

## 🏗️ 系统架构

```mermaid
graph TD;
    A[浏览器端: HireMe Agent 插件] -->|点击抓取| B(当前招聘网页)
    B -->|DOM解析 / 全量文本兜底| C[提取岗位信息 JSON]
    C -->|POST /add_job| D[本地 Flask 接收器 receiver.py]
    D -->|URL去重写入| E[(热数据池 collected_jobs.json)]
    
    F[个人简历 my_resume.md] --> G[AI 大脑 agent_brain.py]
    E -->|MCP 协议读取 / 熔断机制| G
    G -->|Prompt 封装| H((DeepSeek API))
    H -->|返回深度分析战报| G
    G -->|移动数据| I[(历史冷库 history_jobs.json)]
    G -->|调用 WxPusher| J[微信客户端推送]

```

## 📂 项目结构

```text
HireMe-Agent/
├── HireMe_Extension/      # Chrome/Edge 浏览器捕获插件目录
│   ├── manifest.json      # 插件配置文件 (Manifest V3)
│   ├── popup.html         # 插件交互 UI
│   └── popup.js           # 核心降维提取逻辑与数据发送脚本
├── receiver.py            # Flask 数据接收与去重中枢
├── agent_brain.py         # AI 智能体主程序 (DeepSeek 交互与推送逻辑)
├── mcp_server.py          # MCP 工具服务器 (管理岗位数据的热/冷切换)
├── mcp_resume_server.py   # MCP 工具服务器 (读取个人简历)
├── my_resume.md           # 个人简历文本 (需用户自行完善)
├── .env                   # 环境变量配置文件 (API Keys)
└── requirements.txt       # Python 依赖清单

```

## ⚙️ 环境依赖与配置

### 1. Python 环境设置

确保已安装 Python 3.8+，然后执行以下命令安装依赖：

```bash
pip install -r requirements.txt

```

### 2. 环境变量配置 (`.env`)

在项目根目录创建或编辑 `.env` 文件，填入你的密钥：

```env
# 大模型 API 密钥
DEEPSEEK_API_KEY=your_deepseek_api_key_here
# 微信推送 WxPusher 配置
WXPUSHER_APP_TOKEN=your_wxpusher_app_token_here
WXPUSHER_UID=your_wxpusher_uid_here

```

### 3. 安装浏览器插件

1. 打开 Chrome 或 Edge 浏览器，进入扩展程序管理页 (`chrome://extensions/` 或 `edge://extensions/`)。
2. 开启右上角的 **“开发人员模式”**。
3. 点击 **“加载解压缩的扩展”**，选择项目中的 `HireMe_Extension` 文件夹。

---

## 🚀 操作指南（日常使用流）

本系统采用**前后端解耦**的双终端工作流，请遵循以下步骤操作：

### 步骤一：启动后台接收器（接待员）

开启一个终端（Terminal A），运行数据接收中枢。该脚本将挂载在本地后台监听 `5000` 端口：

```bash
python receiver.py

```

*(提示：请保持该终端常驻后台，不可关闭)*

### 步骤二：浏览器漫游与数据捕获

1. 在浏览器中打开任意招聘网站（Boss直聘、智联招聘、牛客网、前程无忧等）。
2. 点开你感兴趣的**职位详情页**。
3. 点击浏览器右上角的 **HireMe Agent 捕获器** 插件，点击 **“发送给 AI 评估”**。
4. 插件显示 `✅ 成功发送`，终端 A 会同步打印 `📥 成功接收岗位`。
*(系统内置 URL 去重机制，重复点击会被自动拦截。数据将暂存于 `collected_jobs.json` 热池中)*

### 步骤三：召唤 AI 大脑进行深度分析

当收集了若干个岗位后（建议 5-8 个最佳），开启**另一个全新终端**（Terminal B），运行分析脚本：

```bash
python agent_brain.py

```

1. 大脑将自动读取热池数据并切片（防大模型 Token 溢出）。
2. 调用 DeepSeek 进行简历与岗位的多维交叉比对。
3. 分析完成后，数据将自动归档至 `history_jobs.json` 永久保存。
4. 打开手机微信，接收极具深度的万字求职战报！

## 💡 进阶使用技巧

* **时光倒流（重新分析历史岗位）**：如果想让 AI 重新分析某个老岗位，只需打开 `history_jobs.json`，将对应岗位的 JSON 代码块复制，并在根目录新建/粘贴进 `collected_jobs.json` 文件中，再次运行 `agent_brain.py` 即可。
* **修改单次分析上限**：默认单次分析上限为 8 个岗位。若需调整，请修改 `mcp_server.py` 中的 `process_jobs = jobs[:8]` 切片数值。

## 📄 License

This project is licensed under the MIT License.

---

你可以把这份文档先保存起来。有了这份专业的 README，你的项目在 GitHub 上绝对能让人眼前一亮。接下来，需要我教你怎么把这个项目用 Git 推送到你的 GitHub 仓库（`ctrlctrlx`）里吗？