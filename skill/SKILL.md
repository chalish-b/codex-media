---
name: media
description: "Hear and see audio and video files: speech and lyrics in any language, music, sound effects, tone of voice, what happens on screen, and when each happens. Use whenever a task involves listening to or watching an audio or video file (songs, sound effects, voice notes, podcasts, clips, screen captures, gameplay), or the user refers back to one."
---

# Watching and listening to audio and video

You take in an audio or video file through two channels, both from `functions.exec` scripts: its sound with `listen`, and its picture as frames you make with `ffmpeg`. Media should reach you only through `audio()` and `image()`. Text output of base64 or raw data costs far more and tells you nothing.

Start with `ffprobe`: it tells you a file's length, video size and audio tracks without loading anything, so you can plan before you spend. If the user gives a time, go straight to it. If they share only a file, briefly describe what happens.

With video, sound is the cheap channel and frames are where the budget goes. It usually pays to listen first and take a coarse look, then let those decide where to look closely: speech, music changes, impacts, silence. Each tool call also rereads your whole context, so a few larger calls beat many small ones. If the task is bigger than your context, work in passes. Clean up temp files when you're done.

## Listening

The `media` MCP tool `listen(path, start, end, track)` returns the sound of a file, up to 10 minutes per call. `start` and `end` are in seconds, and `track` picks the audio track, starting at 1. Play the result with `audio()`, or print the error if the call failed:

```js
const r = await tools.mcp__media__listen({ path, start: 0, end: 600 });
r.isError ? text(r.content[0].text) : audio(r.content[0]);
```

Audio takes about 20 tokens per second of context, but Codex never keeps more than about 23 minutes of it, so even a long file stays under about 30k tokens.

A clip you've played stays in your context like an image does, with two things to know:

- **Play at most 10 minutes of audio per `functions.exec` script**, as one long clip or several short ones. More than that can exceed the script's output limit, and the extra clips get cut. If you see `[omitted N audio items ...]`, that's what happened: you haven't heard those clips, so play them again in a separate script.
- **Only about 23 minutes of audio stay in your context**, so two full-length clips. When a new clip goes over that, Codex deletes the oldest audio without telling you. There's no placeholder: the old `listen` call still looks successful, but its sound is gone, and so is your reasoning from after it. Your messages, tool calls and files stay.

So with a long file, write down what you heard, with timestamps, in a message or file after each clip, before you play the next. For anything older, rely on those notes or play that part again.

To get through a long file faster, make a sped-up copy with ffmpeg's `atempo` (up to about 2×, the pitch stays the same). It takes half the time and calls. Timestamps in the copy are scaled by the speed. Replay the parts that matter at normal speed for exact words and short sounds.

You hear everything as 24 kHz mono, whatever the source: no stereo, and nothing above 12 kHz. When a task depends on those, such as panning or high-end detail in a mix, turn them into something you can perceive: one channel at a time, left minus right for what differs between them, a pitched-down copy to bring high frequencies into range, or a spectrogram image.

## Watching

Make frames with `ffmpeg` and look at them with `view_image`, passing the result to `image()`. Anything ffmpeg can produce is fair game: single frames, frames at a rate, crops, grids.

An image costs about width × height ÷ 784 tokens, whatever it contains. For a 16:9 frame:

| Width | Tokens | What you can make out |
|---|---:|---|
| 320 | ~80 | Scenes, shapes, where things happen |
| 640 | ~300 | Normal text, faces, objects |
| 960 | ~620 | Small text and dense UI |
| 1280 | ~1,100 | Tiny details; rarely worth it |

Since cost follows pixels, the way to save is sending fewer of them: smaller frames, fewer frames, or only the part of the frame that matters. Some ways that have worked well:

- Match density and size to the question: sparse and small for what happens over an hour, dense over a few seconds for how something moves, one large frame for fine text.
- Decode once, pick later: extract frames at a steady rate into a temp folder, with the time in the filename, then view only the ones you need. Every later look then costs only its pixels.
- Crop to what matters. A subtitle band, a UI panel or a face is a fraction of the frame and of the cost. Stacking crops from many frames into one image lets you read a whole run of subtitles at once.
- Grids of consecutive frames show a short moment's motion in one image. Track which time each tile is, since the grid doesn't say.

## Grounding

Base what you say on what you actually heard and saw, with timestamps the user can check. Say when a video has no audio track, and when something was outside what you looked at or listened to.
