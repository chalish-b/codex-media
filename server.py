# /// script
# requires-python = ">=3.12"
# dependencies = ["mcp>=2"]
# ///
"""MCP server that lets a model hear local audio and video files.

Codex can open an image file, but it has no equivalent for audio, and its shell
only returns text. listen fills that gap. Video needs no tool here: the model
makes frames with ffmpeg and opens them with view_image.
"""
import base64, subprocess
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import AudioContent

mcp = MCPServer("media")

# Codex fits about 16 minutes of audio in one tool result, and keeps the newest
# ~23 minutes in the conversation, dropping whole clips. At 10 minutes a clip
# always arrives, and the last two stay available together.
MAX_MINUTES_PER_CALL = 10


def run(cmd: list[str]) -> bytes:
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise ToolError(r.stderr.decode(errors="replace")[-500:])
    return r.stdout


@mcp.tool()
def listen(path: str, start: float = 0, end: float | None = None, track: int = 1) -> list:
    """Hear up to 10 minutes of a local audio or video file. Returns one audio
    block to pass to audio(), or a text block saying what went wrong.

    start/end: seconds; end defaults to the end of the file.
    track: audio track number, starting at 1.
    """
    duration = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", path]))
    end = duration if end is None else min(end, duration)
    if end <= start:
        raise ToolError(f"Nothing to hear: start is {start:g} s and the range ends at {end:g} s.")
    if end - start > MAX_MINUTES_PER_CALL * 60:
        raise ToolError(f"listen returns at most {MAX_MINUTES_PER_CALL} minutes per call, and this "
                        f"range is {(end - start) / 60:.1f}. Ask for a shorter range.")
    # The model hears 24 kHz mono whatever it's sent, so send that, compressed.
    audio = run(["ffmpeg", "-nostdin", "-v", "error", "-ss", str(start), "-i", path,
                 "-t", str(end - start), "-map", f"0:a:{track - 1}", "-vn",
                 "-ac", "1", "-ar", "24000", "-c:a", "libopus", "-b:a", "32k",
                 "-application", "audio", "-f", "ogg", "-"])
    return [AudioContent(type="audio", mimeType="audio/ogg",
                         data=base64.b64encode(audio).decode())]


if __name__ == "__main__":
    mcp.run()
