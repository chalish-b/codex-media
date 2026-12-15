# codex-media

A Codex skill for watching and listening to video and audio files, plus the one small tool it needs.

Give Codex a path and ask: what happens in this recording, transcribe the song, does the sound land on the hit. Attached files work too if your app passes Codex their path, as T3 Code does.

## Why

OpenAI's Video Understanding plugin does something similar, but it uploads the whole file first, and anything over 512 MB fails. Here the file is cut up on your machine, and only the frames and audio the model asks for are sent. Large files are fine, and long ones are handled in pieces.

It also leaves the model free to decide how to look. Video is just `ffmpeg` and Codex's own image viewer, so it can pull single frames, crop to the subtitles, or tile a second of motion into a grid. The skill explains what things cost and what has worked well, and leaves the rest to the model.

## Why there's an MCP server

Codex can open an image file, but it has no equivalent for audio. The model has to print audio through the shell as base64 text, in small pieces because shell output is capped. In one test, GPT-6.3 Astra needed 31 tool calls to hear a 13-minute recording that way, and ended up with 45-second clips at phone-call quality. With `listen`, it takes two.

## Setup

Needs `ffmpeg`, `uv`, and a Codex model that accepts audio. Tested with GPT-6.3 Astra.

```sh
git clone https://github.com/chalish-b/codex-media
cd codex-media
codex mcp add media -- uv run --script "$PWD/server.py"
mkdir -p ~/.agents/skills
ln -s "$PWD/skill" ~/.agents/skills/media
```

If you have the Video Understanding plugin, turn it off, or Codex will likely pick it instead. If Codex ignores the skill, set `omit_skill_descriptions = false` under `[features]` in `~/.codex/config.toml`; some versions hide skill descriptions from the model.

## Limits of the model and Codex

These apply however the audio gets in, with or without this tool:

- The model hears everything as 24 kHz mono, so no stereo and nothing above 12 kHz.
- Codex keeps only the newest 23 minutes or so of audio in context. For longer files, the skill has the model take notes and replay what it needs.

## License

MIT
