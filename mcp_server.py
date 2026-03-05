"""MCP tool server — 从本地 collected_jobs.json 读取岗位，含防 Token 超载熔断与冷热数据分离归档。"""

import json
import os

from fastmcp import FastMCP

# ── 初始化 MCP 服务 ────────────────────────────────────────────────────────
mcp = FastMCP("HireMe_Scraper")

# ── 常量定义 ───────────────────────────────────────────────────────────────
DATA_FILE    = 'collected_jobs.json'   # 热池：待分析队列
ARCHIVE_FILE = 'history_jobs.json'     # 冷库：已处理归档


@mcp.tool()
def get_latest_jobs(keyword: str = "") -> str:
    """从本地热池读取岗位（熔断上限 6 条），自动归档至冷库并刷新热池。

    熔断机制：每次最多向大模型投喂 6 个岗位，防止 Token 超载。
    冷热分离：处理过的岗位追加归档至 history_jobs.json，
              剩余未处理岗位写回 collected_jobs.json 或在耗尽时删除文件。

    Args:
        keyword: 保留兼容参数，当前版本不使用。

    Returns:
        JSON 字符串，包含本次待分析的岗位列表（最多 6 条），
        或在池为空时返回包含 error 字段的 JSON。
    """
    # ── 1. 检查热池文件是否存在 ───────────────────────────────────────────
    if not os.path.exists(DATA_FILE):
        return json.dumps([{"error": "AI 分析池为空，请先使用 Edge 插件添加岗位！"}], ensure_ascii=True)

    with open(DATA_FILE, "r", encoding="utf-8") as f:
        jobs = json.load(f)

    # ── 2. 检查是否读出空列表 ─────────────────────────────────────────────
    if not jobs:
        return json.dumps([{"error": "AI 分析池为空，请先使用 Edge 插件添加岗位！"}], ensure_ascii=True)

    # ── 3. 【熔断机制】每次最多处理 6 条，防止大模型 Token 超载 ──────────
    process_jobs = jobs[:6]
    remain_jobs  = jobs[6:]

    # ── 4. 【热池更新】有剩余写回热池，无剩余则删除文件 ──────────────────
    if remain_jobs:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(remain_jobs, f, ensure_ascii=False, indent=2)
    else:
        os.remove(DATA_FILE)

    # ── 5. 【冷库归档】将本次处理的岗位追加写入历史归档文件 ──────────────
    if os.path.exists(ARCHIVE_FILE):
        with open(ARCHIVE_FILE, "r", encoding="utf-8") as f:
            archive = json.load(f)
    else:
        archive = []

    archive.extend(process_jobs)

    with open(ARCHIVE_FILE, "w", encoding="utf-8") as f:
        json.dump(archive, f, ensure_ascii=False, indent=2)

    # ── 6. 返回本次待分析岗位给大脑 ──────────────────────────────────────
    return json.dumps(process_jobs, ensure_ascii=True)


if __name__ == "__main__":
    mcp.run()