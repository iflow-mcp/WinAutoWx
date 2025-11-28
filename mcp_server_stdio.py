#!/usr/bin/env python3
"""
MCP Server for WinAutoWx using standard MCP library
"""

import asyncio
import json
import os
import sys
from typing import Any, Dict, List

import httpx
from mcp.server import Server
from mcp.types import Tool, TextContent
import mcp.server.stdio

API_URL = os.environ.get("WEIXIN_API_URL", "http://127.0.0.1:8000")

# Create server instance
server = Server("weixin-auto-sender")

@server.list_tools()
async def list_tools() -> List[Tool]:
    """List available tools."""
    return [
        Tool(
            name="send_messages",
            description="向好友/群聊发送消息（通过本地 HTTP 自动化服务）",
            inputSchema={
                "type": "object",
                "properties": {
                    "friends": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "好友或群聊名称列表"
                    },
                    "messages": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "要发送的消息列表"
                    },
                    "backend": {
                        "type": "string",
                        "enum": ["uia", "win32"],
                        "default": "win32",
                        "description": "自动化后端"
                    },
                    "ctrl_enter": {
                        "type": "boolean",
                        "default": False,
                        "description": "是否使用 Ctrl+Enter 发送"
                    },
                    "friend_delay": {
                        "type": "number",
                        "default": 0.5,
                        "description": "切换到聊天后的等待秒数"
                    },
                    "message_delay": {
                        "type": "number",
                        "default": 0.2,
                        "description": "每条消息输入/发送时的等待秒数"
                    },
                    "no_launch": {
                        "type": "boolean",
                        "default": False,
                        "description": "若未运行则不要自动启动 Weixin"
                    },
                    "verbose": {
                        "type": "boolean",
                        "default": False,
                        "description": "是否输出详细日志"
                    }
                },
                "required": ["friends", "messages"]
            }
        ),
        Tool(
            name="dump_controls",
            description="导出 Weixin 主窗口的前若干个控件信息（通过本地 HTTP 自动化服务）",
            inputSchema={
                "type": "object",
                "properties": {
                    "backend": {
                        "type": "string",
                        "enum": ["uia", "win32"],
                        "default": "win32",
                        "description": "自动化后端"
                    },
                    "verbose": {
                        "type": "boolean",
                        "default": True,
                        "description": "是否输出详细日志"
                    }
                }
            }
        )
    ]

@server.call_tool()
async def call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
    """Handle tool calls."""
    if name == "send_messages":
        return await send_messages_tool(arguments)
    elif name == "dump_controls":
        return await dump_controls_tool(arguments)
    else:
        raise ValueError(f"Unknown tool: {name}")

async def send_messages_tool(arguments: Dict[str, Any]) -> List[TextContent]:
    """Send messages to WeChat friends/groups."""
    try:
        async with httpx.AsyncClient(timeout=60.0, trust_env=False) as client:
            resp = await client.post(
                f"{API_URL}/send",
                json=arguments
            )
            resp.raise_for_status()
            result = resp.json()
            return [TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]
    except Exception as e:
        return [TextContent(type="text", text=f"Error: {str(e)}")]

async def dump_controls_tool(arguments: Dict[str, Any]) -> List[TextContent]:
    """Dump WeChat window controls."""
    try:
        async with httpx.AsyncClient(timeout=60.0, trust_env=False) as client:
            resp = await client.post(
                f"{API_URL}/dump",
                json=arguments
            )
            resp.raise_for_status()
            result = resp.json()
            return [TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]
    except Exception as e:
        return [TextContent(type="text", text=f"Error: {str(e)}")]

async def main():
    """Entry point for the MCP server"""
    async with mcp.server.stdio.stdio_server(server) as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())