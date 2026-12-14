# /// script
# dependencies = ["mcp"]
# ///
"""Calls each tool over stdio and prints what came back and how long it took.

Usage: uv run --script client_test.py /abs/path/server.py /abs/path/recording.mp4
"""
import asyncio, sys, time
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

CALLS = [
    ("probe", {}),
    ("listen", {"end": 30}),
    ("listen", {}),
    ("watch", {"start": 300}),
    ("watch", {"start": 300, "end": 310, "fps": 2, "width": 320}),
    ("watch", {"start": 0, "end": 600, "fps": 1, "width": 640}),  # over the limit
]


async def main():
    p = StdioServerParameters(command="uv", args=["run", "--script", sys.argv[1]])
    async with stdio_client(p) as (r, w), ClientSession(r, w) as s:
        await s.initialize()
        for tool, args in CALLS:
            t = time.monotonic()
            res = await s.call_tool(tool, {"path": sys.argv[2], **args})
            kinds = [c.type for c in res.content]
            summary = {k: kinds.count(k) for k in dict.fromkeys(kinds)}
            first = res.content[0].text if res.content[0].type == "text" else ""
            labels = [c.text for c in res.content[1:] if c.type == "text"][:3]
            print(f"{tool} {args} error={res.is_error} {summary} {time.monotonic() - t:.2f}s")
            print(f"  {first[:300]}")
            if labels:
                print(f"  labels: {labels}")


asyncio.run(main())
