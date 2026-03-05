"""MCP tool server for resume data."""

from pathlib import Path

from fastmcp import FastMCP

mcp = FastMCP("HireMe_Resume")


@mcp.tool()
def get_my_resume() -> str:
    """获取候选人杨冲的真实简历和技术栈信息。"""
    resume_path = Path(__file__).with_name("my_resume.md")
    return resume_path.read_text(encoding="utf-8")


if __name__ == "__main__":
    mcp.run()
