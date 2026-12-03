"""Optional MCP bridge. Discover the installed Edits server's real tool schema first.
Run on the operator's Mac; no guessed Edits tool names or automatic mutations.
pip install 'mcp>=1.12,<2'
"""
import argparse, asyncio, json, os
async def main():
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    p=argparse.ArgumentParser()
    p.add_argument("--tool");p.add_argument("--arguments",default="{}");p.add_argument("--confirm",action="store_true")
    a=p.parse_args()
    command=os.environ["EDITS_MCP_COMMAND"]
    args=json.loads(os.getenv("EDITS_MCP_ARGS","[]"))
    async with stdio_client(StdioServerParameters(command=command,args=args)) as (r,w):
        async with ClientSession(r,w) as session:
            await session.initialize()
            found=(await session.list_tools()).tools
            if not a.tool:
                print(json.dumps([t.model_dump(mode="json") for t in found],indent=2));return
            if not a.confirm or a.tool not in json.loads(os.getenv("EDITS_ALLOWED_TOOLS","[]")) or a.tool not in {t.name for t in found}:
                raise SystemExit("Tool requires explicit confirmation, allowlist and discovery")
            result=await session.call_tool(a.tool,json.loads(a.arguments))
            print(result.model_dump_json(indent=2))
if __name__=="__main__": asyncio.run(main())
