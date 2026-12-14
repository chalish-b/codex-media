# /// script
# requires-python = ">=3.12"
# dependencies = ["mcp"]
# ///
"""Test MCP server: hands a recording's audio straight to the model as an audio block."""
import base64, json, subprocess, time
from mcp.server.mcpserver import MCPServer
from mcp_types import AudioContent, TextContent

mcp = MCPServer("media")


@mcp.tool()
def listen(path: str, start: float = 0, end: float | None = None, track: int = 1) -> list:
    """Hear a stretch of a local audio or video file.

    path: absolute path. start/end: seconds (end defaults to the end of the file).
    track: audio track number starting at 1 (OBS recordings: 1 is the master mix).
    Returns the audio as 32 kbps mono Opus: fine for speech and general sound,
    no stereo image and some loss of fine detail.
    """
    t0 = time.monotonic()
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-ss", str(start), "-i", path,
           "-map", f"0:a:{track - 1}", "-vn"]
    if end is not None:
        cmd += ["-t", str(end - start)]
    cmd += ["-ac", "1", "-ar", "24000", "-c:a", "libopus", "-b:a", "32k",
            "-application", "audio", "-f", "ogg", "-"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode()[-500:])
    ms = round((time.monotonic() - t0) * 1000)
    info = {"start": start, "end": end, "track": track, "bytes": len(r.stdout), "extract_ms": ms}
    return [TextContent(type="text", text=json.dumps(info)),
            AudioContent(type="audio", mimeType="audio/ogg",
                         data=base64.b64encode(r.stdout).decode())]


if __name__ == "__main__":
    mcp.run()
