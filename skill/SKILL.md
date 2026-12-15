---
name: media
description: "Hear and see audio and video files: speech and lyrics in any language, music, sound effects, tone of voice, what happens on screen, and when each happens. Use whenever a task involves listening to or watching an audio or video file (songs, sound effects, voice notes, podcasts, clips, screen captures, gameplay), or the user refers back to one."
---

# Watching and listening to audio and video

You perceive an audio or video file through two channels, both from your `functions.exec` runner:

- Sound: the `media` MCP tool `listen(path, start, end, track)` returns up to 10 minutes of a file as one audio block, or a text block if something went wrong. Times are in seconds, and `end` defaults to the end of the file. To hear it: `for (const b of (await tools.mcp__media__listen({path, start, end})).content) b.type === "audio" ? audio(b) : text(b.text)`
- Picture: frames are images. Make them with `ffmpeg` and look at them with `view_image`, passing the result to `image()`. Anything ffmpeg can produce is fair game: single frames, frames at a rate, crops, grids.

Media should reach you only through `audio()` and `image()`. Text output of base64 or raw data costs far more and tells you nothing.

## What things cost

`ffprobe` tells you a file's length, video size and audio tracks without loading anything, so you can plan before you spend.

- Audio is about 20 tokens per second: 10 minutes is about 12k, an hour about 74k.
- An image costs about width × height ÷ 784 tokens, whatever it contains. For a 16:9 frame:

| Width | Tokens | What you can make out |
|---|---:|---|
| 320 | ~80 | Scenes, shapes, where things happen |
| 640 | ~300 | Normal text, faces, objects |
| 960 | ~620 | Small text and dense UI |
| 1280 | ~1,100 | Tiny details; rarely worth it |

Since cost follows pixels, the way to save is sending fewer of them: smaller frames, fewer frames, or only the part of the frame that matters. Each tool call also rereads your whole context, so a few larger calls beat many small ones.

## Long audio

Codex limits audio separately from your context window, so a long file is something you work through, not something you hold all at once:

- One full-length `listen` per runner call. A single result fits about 16 minutes of audio; a clip that doesn't fit is replaced with `[omitted N audio items ...]`, and you haven't heard it.
- You keep the newest 23 minutes or so. After that, each new clip pushes out the oldest one, which shows up as "context compacted".
- When a clip is pushed out, your thinking from after it goes too. Messages and files stay. So after each clip, write down what you heard, with timestamps, in a message or a file.

You can replay any stretch of the file whenever you need to hear it again.

## Approach

Listening to the whole soundtrack is cheap when it fits, and it tells you where things happen: speech, music changes, impacts, silence. Frames are where the budget goes, so it usually pays to let the sound and a coarse look decide where to spend them.

Some ways to look and listen that have worked well:

- Decode once, pick later: extract frames at a steady rate into a temp folder, with the time in the filename, then view only the ones you need. Every later look then costs only its pixels.
- Crop to what matters. A subtitle band, a UI panel or a face is a fraction of the frame and of the cost. Stacking crops from many frames into one image lets you read a whole run of subtitles at once.
- Grids of consecutive frames show a short moment's motion in one image. Track which time each tile is, since the grid doesn't say.
- For long audio, a sped-up copy (up to about 2×, made with ffmpeg's `atempo`, which keeps the pitch) gives you the shape of the whole thing in half the tokens and calls. Timestamps in it are scaled by the speed. Replay the parts that matter at normal speed for exact words and short sounds.
- Match density and size to the question: sparse and small for what happens over an hour, dense over a few seconds for how something moves, one large frame for fine text.

If the user gives a time, go straight to it. If they share only a file, briefly describe what happens. If the task is bigger than your context, work in passes. Clean up temp files when you're done.

## Grounding

Base what you say on what you actually heard and saw, with timestamps the user can check. Say when a video has no audio track, and when something was outside what you looked at or listened to.

## What you can hear

Every recording reaches you as 24 kHz mono, whatever the source and however it's delivered. That's how the model takes in audio, not something `listen` does: you can't hear stereo, and you can't hear anything above 12 kHz. `listen` sends compact 32 kbps mono only so long stretches travel quickly; a higher-quality source would sound mostly the same to you.

When a task depends on what you can't hear directly, such as stereo width, panning or high-end detail in a mix, turn it into something you can: derived files from ffmpeg (one channel at a time, left minus right for what differs between channels, a pitched-down copy to bring high frequencies into range), or a spectrogram image to look at.
