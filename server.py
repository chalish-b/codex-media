# /// script
# requires-python = ">=3.12"
# dependencies = ["mcp>=2"]
# ///
"""MCP server that lets a model hear local recordings.

Codex has no tool that reads an audio file into the model's context, and the
shell can only return text, so listen returns audio as a native block. Video
needs no tool here: the model makes frames with ffmpeg and views them with
view_image.
"""
import base64, json, subprocess
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import AudioContent, TextContent

mcp = MCPServer("media")

# Measured on Astra: audio costs ~20 tokens per second.
AUDIO_TOKENS_PER_SECOND = 20
# Codex drops the whole MCP connection when one message passes 8 MiB. This
# audio runs ~5.4 KB/s once base64-encoded, so 20 minutes (~6.5 MB) stays
# well under it; longer stretches are refused before anything is sent.
MAX_SECONDS_PER_CALL = 20 * 60


def _run(cmd: list[str]) -> bytes:
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise ToolError(r.stderr.decode()[-500:])
    return r.stdout


@mcp.tool()
def listen(path: str, start: float = 0, end: float | None = None, track: int = 1) -> list:
    """Hear a stretch of a local audio or video file. Pass the audio block to
    audio() to hear it.

    start/end: seconds; end defaults to the end of the file.
    track: audio track number, starting at 1 (default: the first track).
    One call carries up to 20 minutes. For longer files, call listen for
    consecutive ranges inside one runner call and pass each block to audio().
    The audio is 32 kbps mono Opus: fine for speech and general sound, no
    stereo image and some loss of fine detail.
    """
    duration = float(_run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                           "-of", "csv=p=0", path]))
    end = duration if end is None else min(end, duration)
    if end <= start:
        raise ToolError(f"Nothing to return: start {start} is not before end {end}.")
    if end - start > MAX_SECONDS_PER_CALL:
        raise ToolError(f"{end - start:.0f} s is over the {MAX_SECONDS_PER_CALL} s one call "
                        f"can carry. Call listen for consecutive ranges of up to "
                        f"{MAX_SECONDS_PER_CALL} s inside one runner call.")
    est = round((end - start) * AUDIO_TOKENS_PER_SECOND)
    audio = _run(["ffmpeg", "-nostdin", "-v", "error", "-ss", str(start), "-i", path,
                  "-t", str(end - start), "-map", f"0:a:{track - 1}", "-vn",
                  "-ac", "1", "-ar", "24000", "-c:a", "libopus", "-b:a", "32k",
                  "-application", "audio", "-f", "ogg", "-"])
    header = {"range": [start, round(end, 3)], "track": track, "est_tokens": est}
    return [TextContent(type="text", text=json.dumps(header)),
            AudioContent(type="audio", mimeType="audio/ogg",
                         data=base64.b64encode(audio).decode())]


if __name__ == "__main__":
    mcp.run()
