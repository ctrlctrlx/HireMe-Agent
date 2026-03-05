"""Main controller for the MCP-based job-matching agent."""

import asyncio
import os
import sys

import requests
from dotenv import load_dotenv
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from openai import AsyncOpenAI


def _extract_text(result) -> str:
    """从 MCP 工具返回结果中提取文本内容。"""
    if result and result.content:
        return getattr(result.content[0], "text", "") or ""
    return ""


async def main() -> None:
    load_dotenv()

    # ── 鉴权与客户端初始化 ────────────────────────────────────────────────
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise RuntimeError("❌ 缺少环境变量 DEEPSEEK_API_KEY，请检查 .env 文件。")

    client = AsyncOpenAI(
        api_key=api_key,
        base_url="https://api.deepseek.com",
    )

    # ── MCP 服务器参数 ────────────────────────────────────────────────────
    job_server_params = StdioServerParameters(
        command=sys.executable,
        args=["mcp_server.py"],
    )
    resume_server_params = StdioServerParameters(
        command=sys.executable,
        args=["mcp_resume_server.py"],
    )

    try:
        async with stdio_client(job_server_params) as (read_job, write_job):
            async with stdio_client(resume_server_params) as (read_resume, write_resume):
                async with ClientSession(read_job, write_job) as session_job:
                    async with ClientSession(read_resume, write_resume) as session_resume:

                        await session_job.initialize()
                        await session_resume.initialize()

                        # ── 步骤一：读取简历 ───────────────────────────
                        print("📄 步骤一：正在读取候选人简历...")
                        result_resume = await session_resume.call_tool(
                            "get_my_resume", arguments={}
                        )
                        resume_data = _extract_text(result_resume)
                        if not resume_data:
                            print("⚠️ 简历数据为空，请检查 my_resume.md 是否存在。")

                        # ── 步骤二：LLM 规划决策，多维度关键词召回矩阵 ──
                        print("🧠 步骤二：正在让 DeepSeek 分析简历，决策多维度召回关键词...")
                        planning_prompt = (
                            "你是一个求职专家。"
                            f"这是我的简历：{resume_data}。"
                            "请为我提取最适合在招聘网站上搜索的【3个不同的核心技术岗位关键词】"
                            "（要涵盖不同方向，例如：端侧部署,强化学习,SLAM）。"
                            "严格要求：只输出这3个词，用英文逗号分隔，"
                            "绝对不要任何标点符号、换行和多余解释。"
                        )
                        planning_resp = await client.chat.completions.create(
                            model="deepseek-chat",
                            messages=[{"role": "user", "content": planning_prompt}],
                        )
                        search_keyword = (
                            planning_resp.choices[0].message.content.strip()
                            if planning_resp.choices
                            else "边缘计算,强化学习,SLAM"
                        )
                        print(f"🧠 大脑决定的今日召回关键词矩阵: {search_keyword}")

                        # ── 步骤三：工具执行，动态抓取岗位 ─────────────
                        print(f"🔍 步骤三：正在用关键词「{search_keyword}」抓取 Boss 直聘岗位...")
                        result_jobs = await session_job.call_tool(
                            "get_latest_jobs", arguments={"keyword": search_keyword}
                        )
                        jobs_data = _extract_text(result_jobs)
                        if not jobs_data:
                            print("⚠️ 岗位数据为空，请检查 mcp_server.py 的爬虫逻辑。")

                        # ── 步骤四：终极匹配，生成分析报告 ──────────────
                        print("📊 步骤四：正在调用 DeepSeek 进行深度匹配分析，请稍候...")
                        match_prompt = (
                            "你是资深 AI 面试官，请严格遵守以下三条核心规则对每个岗位逐一进行深度分析：\n\n"
                            "【规则1 · 全维度展示】\n"
                            "针对每个岗位，必须在报告中清晰列出：薪资范围、工作地区、学历要求、"
                            "经验要求、公司性质、以及福利标签，不可遗漏任何一项。\n\n"
                            "【规则2 · 高阶避坑判定】\n"
                            "在匹配度评估时，除技能匹配外，还须严格审查以下三项避坑维度：\n"
                            "  - 若岗位面向【应届生/实习生】且 HR 近期活跃（如「刚刚活跃」或「3日内活跃」），"
                            "请显著提高推荐优先级；\n"
                            "  - 若岗位要求【3年及以上社招经验】、或【岗位发布时间距今超过1个月（即为僵尸岗）】、"
                            "或【HR长期不活跃（如超过半月）】，请立即以醒目文字输出 ⚠️ 避坑警告，"
                            "建议候选人降低或放弃投递该岗位。\n\n"
                            "【规则3 · 溯源投递闭环】\n"
                            "在每个岗位分析段落的最末尾，必须严格使用 Markdown 超链接语法生成一个跳转按钮，"
                            "格式固定为：[🔗 点击一键跳转直达投递](该岗位的 url 字段值)，不得省略或更改格式。\n\n"
                            "---\n"
                            f"候选人真实简历内容如下：\n{resume_data}\n\n"
                            f"Boss 直聘最新抓取的真实岗位数据如下（JSON 格式，"
                            f"搜索关键词：{search_keyword}）：\n{jobs_data}\n\n"
                            "请严格遵循以上三条规则，对每个岗位进行逐一深度分析，"
                            "并在最后给出综合投递优先级排序与总体策略建议。"
                        )
                        match_resp = await client.chat.completions.create(
                            model="deepseek-chat",
                            messages=[{"role": "user", "content": match_prompt}],
                        )
                        report: str = (
                            match_resp.choices[0].message.content
                            if match_resp.choices
                            else "⚠️ DeepSeek 未返回有效内容。"
                        )

                        print("\n" + "=" * 60)
                        print(report)
                        print("=" * 60 + "\n")

                        # ── 步骤五：WxPusher 微信推送 ─────────────────
                        wx_token = os.getenv("WXPUSHER_APP_TOKEN")
                        wx_uid = os.getenv("WXPUSHER_UID")

                        if not wx_token or not wx_uid:
                            print("ℹ️  未配置 WXPUSHER 凭证，跳过微信推送。")
                        else:
                            payload = {
                                "appToken": wx_token,
                                "content": report,
                                "summary": "🔥 HireMe-Agent 今日岗位雷达",
                                "contentType": 3,   # Markdown 格式
                                "uids": [wx_uid],
                            }
                            try:
                                wx_resp = requests.post(
                                    "http://wxpusher.zjiecode.com/api/send/message",
                                    json=payload,
                                    timeout=15,
                                )
                                wx_data = wx_resp.json()
                                if wx_resp.ok and wx_data.get("success"):
                                    print("✅ WxPusher 微信推送成功！")
                                else:
                                    print(f"❌ WxPusher 推送失败：{wx_data}")
                            except Exception as push_err:
                                print(f"❌ WxPusher 请求异常：{push_err}")

    except Exception as exc:
        print(f"❌ Agent 运行出错：{exc}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
