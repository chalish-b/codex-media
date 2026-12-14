---
name: recordings
description: Watch and listen to local video and audio recordings: what happens on screen, speech and lyrics in any language, music, sound effects, tone of voice, and when each happens. Use when the user shares a path to a recording (gameplay, video, screen capture, music, voice notes) or refers back to one.
---

# Watching and listening to recordings

The `media` MCP tools work on local files. Call them from your `functions.exec` runner:

- `probe(path)`: what's in the file (duration, video size and frame rate, audio tracks) without loading any of it.
- `listen(path, start, end, track)`: the audio of a stretch. Pass the audio block to `audio()` to hear it.
- `watch(path, start, end, fps, width)`: frames from a stretch, each labelled with its time. Pass images to `image()` and labels to `text()`. Without `end`, you get the single frame at `start`.

Times are in seconds. Every `listen` and `watch` result starts with a line giving what you received and its approximate token cost. A request estimated above 100k tokens is refused, with the numbers you need to ask for less.

## What things cost

Your context holds about 400k tokens.

- Audio: about 20 tokens per second, 1,200 per minute. 13 minutes is about 16k, an hour about 70k. Loading 13 minutes takes about two seconds.
- A frame costs about width × height ÷ 784 tokens:

| Width | Tokens per 16:9 frame | Good for |
|---|---:|---|
| 320 | ~80 | Skimming: shapes, scenes, where things happen |
| 640 | ~300 | Reading a frame: normal text, faces, objects |
| 960 | ~620 | Small text and dense UI |
| 1280 | ~1,100 | Tiny details in a single frame; rarely worth it |

Larger widths add little. Each call is also a round trip that rereads your whole context, so a few larger requests beat many small ones.

## How to approach a recording

- Probe first when you don't know the recording, and plan from its length: what to listen to, what to skim, and whether it fits in one pass.
- Listen to the whole soundtrack when it fits. It's cheap, and it tells you where things happen: speech, music changes, impacts, silence. Then spend frames where the sound points.
- Skim, then zoom. Skim at 320 across the stretch you care about, look at 640 where something happens, and go to 960 or more only for the frame where small detail matters. Frames you've seen stay in your context; don't request them again.
- Match density to the question: sparse for what happens over an hour, dense over a few seconds for how something moves.
- When sound and picture have to line up, request both for the same short range.
- If the user gives a time, go straight to it. If they share only a recording, briefly describe what happens.
- If the task covers more than fits in your context, such as describing every minute of several hours, work in passes or split the time range across subagents.

## Grounding

Base what you say on what you actually heard and saw, with timestamps the user can check. Say when a recording has no audio track, and when something was outside what you looked at or listened to.

## Quality

Audio comes as 32 kbps mono: fine for speech, lyrics and sound, but without stereo and with some fine detail lost. Work from the original file when the task depends on those.
