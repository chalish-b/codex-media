# /// script
# requires-python = ">=3.12"
# dependencies = ["mcp"]
# ///
"""MCP server that lets a model watch and listen to local recordings.

probe reads what's in a file without loading any media. listen and watch return
a stretch of it as native audio and image blocks, each result starting with a
JSON header that says what was returned and roughly what it costs in tokens.
"""
import base64, json, math, subprocess, tempfile
from pathlib import Path
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import AudioContent, ImageContent, TextContent

mcp = MCPServer("media")

# Measured on Astra: audio costs ~20 tokens per second, and a frame ~1 token
# per 28x28 pixel patch.
AUDIO_TOKENS_PER_SECOND = 20
PIXELS_PER_TOKEN = 784
# One request above this would crowd out most of the model's context, so it's
# refused with the numbers needed to ask for less.
MAX_TOKENS_PER_CALL = 100_000


def _run(cmd: list[str]) -> bytes:
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise ToolError(r.stderr.decode()[-500:])
    return r.stdout


def _probe(path: str) -> dict:
    data = json.loads(_run(["ffprobe", "-v", "error", "-show_format", "-show_streams",
                            "-of", "json", path]))
    video = next((s for s in data["streams"] if s["codec_type"] == "video"), None)
    audio = [s for s in data["streams"] if s["codec_type"] == "audio"]
    info = {"duration": round(float(data["format"]["duration"]), 3)}
    if video:
        num, den = video.get("avg_frame_rate", "0/1").split("/")
        info["video"] = {"width": video["width"], "height": video["height"],
                         "fps": round(int(num) / int(den), 3) if int(den) else None}
    else:
        info["video"] = None
    info["audio_tracks"] = [
        {"track": i + 1, "channels": s.get("channels"),
         **{k: s["tags"][k] for k in ("title", "language") if k in s.get("tags", {})}}
        for i, s in enumerate(audio)]
    return info


def _check_budget(est_tokens: int, what: str):
    if est_tokens > MAX_TOKENS_PER_CALL:
        raise ToolError(f"{what} would cost about {est_tokens:,} tokens, over the "
                         f"{MAX_TOKENS_PER_CALL:,} per-call limit. Ask for a shorter "
                         f"range, fewer frames or a smaller width.")


def _header(**fields) -> TextContent:
    return TextContent(type="text", text=json.dumps(fields))


@mcp.tool()
def probe(path: str) -> list:
    """What's in a local recording, without loading any of it: duration in
    seconds, video size and frame rate, and audio tracks. Costs almost nothing;
    use it to plan how to listen to or watch a recording you don't know yet.
    """
    info = _probe(path)
    info["est_tokens_full_listen"] = round(info["duration"] * AUDIO_TOKENS_PER_SECOND)
    return [_header(**info)]


@mcp.tool()
def listen(path: str, start: float = 0, end: float | None = None, track: int = 1) -> list:
    """Hear a stretch of a local audio or video file. Pass the audio block to
    audio() to hear it.

    start/end: seconds; end defaults to the end of the file.
    track: audio track number, starting at 1 (default: the first track).
    The audio is 32 kbps mono Opus: fine for speech and general sound, no
    stereo image and some loss of fine detail.
    """
    duration = _probe(path)["duration"]
    end = duration if end is None else min(end, duration)
    if end <= start:
        raise ToolError(f"Nothing to return: start {start} is not before end {end}.")
    est = round((end - start) * AUDIO_TOKENS_PER_SECOND)
    _check_budget(est, f"Listening to {end - start:.0f} s")
    audio = _run(["ffmpeg", "-nostdin", "-v", "error", "-ss", str(start), "-i", path,
                  "-t", str(end - start), "-map", f"0:a:{track - 1}", "-vn",
                  "-ac", "1", "-ar", "24000", "-c:a", "libopus", "-b:a", "32k",
                  "-application", "audio", "-f", "ogg", "-"])
    return [_header(range=[start, round(end, 3)], track=track, est_tokens=est),
            AudioContent(type="audio", mimeType="audio/ogg",
                         data=base64.b64encode(audio).decode())]


@mcp.tool()
def watch(path: str, start: float = 0, end: float | None = None, fps: float = 1,
          width: int = 640) -> list:
    """See frames from a local video. Pass each image to image() and each
    label to text().

    start/end: seconds. Without end, returns the single frame at start.
    fps: frames per second over the range. width: frame width in pixels; the
    height follows the video's aspect ratio. Each frame comes with a label
    giving its time.
    """
    info = _probe(path)
    if not info["video"]:
        raise ToolError("This file has no video stream.")
    height = round(width * info["video"]["height"] / info["video"]["width"] / 2) * 2
    if end is None:
        times = [start]
    else:
        end = min(end, info["duration"])
        if end <= start:
            raise ToolError(f"Nothing to return: start {start} is not before end {end}.")
        times = [start + i / fps for i in range(math.ceil((end - start) * fps))]
    est = round(len(times) * width * height / PIXELS_PER_TOKEN)
    _check_budget(est, f"{len(times)} frames at width {width}")

    with tempfile.TemporaryDirectory() as tmp:
        cmd = ["ffmpeg", "-nostdin", "-v", "error", "-ss", str(start), "-i", path]
        if end is None:
            cmd += ["-frames:v", "1", "-vf", f"scale={width}:-2"]
        else:
            cmd += ["-t", str(end - start), "-vf", f"fps={fps},scale={width}:-2"]
        _run(cmd + ["-q:v", "3", f"{tmp}/%06d.jpg"])
        frames = sorted(Path(tmp).glob("*.jpg"))[:len(times)]
        content = [_header(range=[start, end], fps=fps if end is not None else None,
                           frames=len(frames), width=width, est_tokens=est)]
        for t, frame in zip(times, frames):
            content += [TextContent(type="text", text=f"Frame at {round(t, 3):g} s"),
                        ImageContent(type="image", mimeType="image/jpeg",
                                     data=base64.b64encode(frame.read_bytes()).decode())]
    return content


if __name__ == "__main__":
    mcp.run()
