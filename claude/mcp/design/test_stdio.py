# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==1.30.0"]
# ///
"""Run with uv run --script claude/mcp/design/test_stdio.py."""
import asyncio
import json
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def test():
    root = Path(__file__).resolve().parents[3]
    for profile in ("home", "company"):
        config = (root / "claude/mcp" / f"servers.{profile}.json").read_text()
        server = json.loads(config)["mcpServers"]["personal-design"]
        args = [arg.replace("${HOME}/config", str(root)) for arg in server["args"]]
        params = StdioServerParameters(command=server["command"], args=args)
        async with stdio_client(params) as (reader, writer), ClientSession(reader, writer) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            assert [t.name for t in tools] == ["get_design"] and tools[0].annotations.readOnlyHint

            async def call(**args):
                result = await session.call_tool("get_design", args)
                assert not result.isError, result.content
                return result.structuredContent

            listing = await call(query="랜딩 페이지")
            assert listing == await call()
            ids = [r["id"] for r in listing["matches"]]
            assert len(set(ids)) == len(ids) == 4
            assert all(set(r) == {"id", "name", "when"} for r in listing["matches"])
            for word, expected in (("디자인 토큰", ids[:2]), ("재미", ids[2:]),
                                   ("Javii", ["javi"]), ("motion primitives", ["motion-primitives"]),
                                   ("급여 검증", [])):
                assert [r["id"] for r in (await call(query=word))["matches"]] == expected
            details = [await call(id=key) for key in ids]
            assert details[0]["reference"]["tokens"]["title"].startswith("22px")
            assert all("엘리베이터" in d["preferences"] and "viewkit" not in d["preferences"] for d in details)
            assert (await call(id="../../.git/config"))["error"] == "unknown_id"
            assert (await session.call_tool("get_design", {"query": "x"*151})).isError
            print(profile, "OK, characters (listing / all details):",
                  len(json.dumps(listing, ensure_ascii=False)), len(json.dumps(details, ensure_ascii=False)))


if __name__ == "__main__":
    asyncio.run(test())
