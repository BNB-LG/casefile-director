# Local production

Work in one episode directory outside the skill. Keep earlier versions. Use Python 3.10+, FFmpeg and ffprobe on PATH, Pillow and a local TrueType font for the picture. Supply an absolute font with `--font` if detection fails. No commands below require a video account. Never install dependencies, download models or change system settings silently.

## Local readiness and voice

Run the doctor from each intended Python environment. It checks local availability without inspecting account credentials. Render and voice environments may differ. Use an actual short synthesis and a render check to confirm compatibility. A missing voice bank does not prevent writing, storyboarding, handling approved copy or using an existing recording.

```sh
python3 -B "$SK/scripts/brief.py" --intent reuse --doctor
```

Use [Voice](voice.md) to prepare original UTF-8 lines. Use [Layout](layout.md) to adapt the portrait and landscape safe areas. The film language controls voice, captions, titles, evidence labels and reconstruction marks. Preserve all established facts when adapting the writing. Name folders by language and revision. For example, with an English vertical short and an existing local runtime, run the following from the project.

```sh
python3 -B "$SK/scripts/narrate.py" --lang en --lines script.json --out voice-v1
python3 -B "$SK/scripts/preview.py" voice-v1 --lang en --aspect 9:16 --tail 2 --max-seconds 150 --out boards-v1
```

Use `--lang zh` on both commands for a Mandarin cut. Write one pair of localized strings per take in an optional `--cards cards.json` file. The first is a title, the second a visual action. A preview is a timed board with narration, suitable for checking the ending before any paid footage. Label the preview clearly.

For imported audio, align cues to the recording. Direct edits can reference an existing local WAV and captions in plan.json, skipping synthesis and boards. Check the sound at actual playback speed.

## No-key demonstration and original illustration

For an original local portrait proof with no network or video-model call, run `python3 -B "$SK/scripts/demo.py" --lang zh --out demo-v1`. It creates an explicitly fictional caption-only video, with new procedural visuals, SRT, plan and verification metadata. It is not evidence of a real case, and is not a substitute for a finished voiced documentary. Choose or draw your own assets based on sourced context; never reuse third-party footage without rights.

## Final edit

Place assets inside the plan's directory. Copy timing.json captions to the plan, preserving the actual times. Shots start at zero, advance strictly, and end at the next cut or the measured voice duration plus tail. For example, with a 6-second recording and two 5-second videos, this plan needs 3.6 seconds of the first source and 4.4 of the second.

```json
{
  "lang":"en","aspect":"16:9","width":1280,"max_seconds":150,"voice":"voice-v1/narration.wav","tail":2,
  "shots":[
    {"at":0,"src":"coast.mp4","title":"The Empty Tower","kicker":"SCOTLAND    /    1900"},
    {"at":3.6,"src":"lamp.mp4","in":0.2,"note":"THE LANTERN ROOM"}
  ],
  "captions":[[0.4,1.8,"The lantern was ready."],[1.8,3.1,"The tower was empty."],[3.6,5.9,"Who would take the next watch?"]]
}
```

Optional keys include bed, bed_gain and effects such as `[{"at":1.2,"src":"wind.wav","gain":0.08}]`. For a still, use zoom such as [1,1.05] and focus such as [0.5,0.4]. Use stills for intentional inserts. Preserve real motion in action shots. Render proof graphics to local clips first. All raw clip audio is discarded. Use only original or user-authorized audio; otherwise leave music out.

```sh
python3 -B "$SK/scripts/render.py" plan.json --out cut-v1 --check
python3 -B "$SK/scripts/render.py" plan.json --out cut-v1
ffmpeg -v error -xerror -i cut-v1/film.mp4 -f null -
ffmpeg -hide_banner -i cut-v1/film.mp4 -af ebur128=peak=true -f null -
```

The check validates paths, media durations, cue order, title space and the explicit runtime cap. Rendering outputs film.mp4, captions.srt and verify.json in a new directory. Delivery uses the chosen orientation, 30 fps, H.264 and AAC with localized burned-in captions. Verify the final playable duration including audio against the cap. Check the first and last word, silent tail, pronunciation, title visibility, chronological transitions, action contacts and sound onsets. If the last sentence is squeezed, shorten the middle and recut the new voice track.

Use the final cut and its matching SRT for [the social draft](social.md). Rerun that review after each change of timing, language or picture.
