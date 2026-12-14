# /// script
# dependencies = ["mcp"]
# ///
import asyncio, sys, time
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    p = StdioServerParameters(command="uv", args=["run", "--script", sys.argv[1]])
    async with stdio_client(p) as (r, w), ClientSession(r, w) as s:
        await s.initialize()
        for end in (30, 180, None):
            t = time.monotonic()
            res = await s.call_tool("listen", {"path": sys.argv[2], "end": end})
            kinds = [(c.type, len(getattr(c, "data", "") or getattr(c, "text", ""))) for c in res.content]
            print(end, res.is_error, kinds, res.content[0].text if res.content[0].type=="text" else "", f"{time.monotonic()-t:.2f}s")

asyncio.run(main())
