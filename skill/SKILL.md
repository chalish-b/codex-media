---
name: listening
description: Hear local audio and video recordings: speech and lyrics in any language, music, sound effects, tone of voice, and when each happens. Use when the user shares a path to a recording (gameplay, video, music, voice notes) or refers back to one, and the task depends on what can be heard. For local files, prefer this over Video Understanding, which uploads the whole file and fails on large ones.
---

# Listening to recordings

The `media` MCP tool `listen(path, start, end, track)` returns the audio of a local file as an audio block. Call it from your `functions.exec` runner and pass `content[1]` to `audio()` to hear it. Times are in seconds; leave out `end` to get the rest of the file.

## Listen to the whole thing first

Audio is cheap. It costs about 20 tokens per second, or 1,200 per minute: 13 minutes is about 16k tokens, an hour about 70k. Loading a 13-minute recording takes about two seconds. So when you need to find something in a recording, listen to all of it in one call. You'll hear where things are, and the timestamps you hear stay accurate to a second or two across the full length.

Don't scan with many short clips. Each call is another round trip that rereads your whole context, so a series of samples costs more time and tokens than one full listen, and anything between the samples is missed.

## When a range makes sense

- The user gives a time or a stretch, or you already know where it is from an earlier listen.
- You want to replay a short moment to check a word, a sound or an exact time. Replay what you're unsure of, not the whole recording again in pieces.
- The recording is long enough that all of it would crowd your context (several hours). Then listen in a few long stretches rather than many short ones.

## Quality

`listen` gives 32 kbps mono, which is fine for speech, lyrics and sound, but has no stereo image and loses fine detail; work from the original file when the task depends on those.
