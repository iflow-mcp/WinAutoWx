#!/usr/bin/env python3
"""
Simple MCP Server for WinAutoWx
"""

import asyncio
import json
import sys
import os
from typing import Any, Dict

import httpx

API_URL = os.environ.get("WEIXIN_API_URL", "http://127.0.0.1:8000")

class SimpleMCPServer:
    def __init__(self):
        self.tools = {
            "send_messages": {
                "description": "向好友/群聊发送消息（通过本地 HTTP 自动化服务）",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "friends": {"type": "array", "items": {"type": "string"}},
                        "messages": {"type": "array", "items": {"type": "string"}},
                        "backend": {"type": "string", "default": "win32"},
                        "verbose": {"type": "boolean", "default": False}
                    },
                    "required": ["friends", "messages"]
                }
            },
            "dump_controls": {
                "description": "导出 Weixin 主窗口控件信息",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "backend": {"type": "string", "default": "win32"},
                        "verbose": {"type": "boolean", "default": True}
                    }
                }
            }
        }

    async def handle_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Handle MCP request"""
        method = request.get("method")
        request_id = request.get("id")
        
        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {
                        "tools": {}
                    },
                    "serverInfo": {
                        "name": "weixin-auto-sender",
                        "version": "1.0.0"
                    }
                }
            }
        elif method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "tools": [
                        {"name": name, **info}
                        for name, info in self.tools.items()
                    ]
                }
            }
        elif method == "tools/call":
            params = request.get("params", {})
            name = params.get("name")
            arguments = params.get("arguments", {})
            
            if name == "send_messages":
                result = await self.send_messages(arguments)
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": result
                }
            elif name == "dump_controls":
                result = await self.dump_controls(arguments)
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": result
                }
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {"code": -32601, "message": f"Unknown tool: {name}"}
                }
        else:
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {"code": -32601, "message": f"Unknown method: {method}"}
            }

    async def send_messages(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Send messages to WeChat"""
        try:
            async with httpx.AsyncClient(timeout=60.0, trust_env=False) as client:
                resp = await client.post(f"{API_URL}/send", json=arguments)
                resp.raise_for_status()
                result = resp.json()
                return {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}]}
        except Exception as e:
            return {"content": [{"type": "text", "text": f"Error: {str(e)}"}]}

    async def dump_controls(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Dump WeChat controls"""
        try:
            async with httpx.AsyncClient(timeout=60.0, trust_env=False) as client:
                resp = await client.post(f"{API_URL}/dump", json=arguments)
                resp.raise_for_status()
                result = resp.json()
                return {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}]}
        except Exception as e:
            return {"content": [{"type": "text", "text": f"Error: {str(e)}"}]}

    async def run(self):
        """Run the server"""
        while True:
            try:
                line = sys.stdin.readline()
                if not line:
                    break
                
                request = json.loads(line.strip())
                response = await self.handle_request(request)
                
                print(json.dumps(response, ensure_ascii=False))
                sys.stdout.flush()
                
            except Exception as e:
                error_response = {"error": str(e)}
                print(json.dumps(error_response, ensure_ascii=False))
                sys.stdout.flush()

def main():
    """Entry point"""
    server = SimpleMCPServer()
    asyncio.run(server.run())

if __name__ == "__main__":
    main()