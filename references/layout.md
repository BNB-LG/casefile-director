# Picture layout and safe areas

Select language and orientation before commissioning any shots. Generate original motion and draw evidence graphics in the delivery aspect whenever possible. Vertical and landscape edits can share the recording and timed captions. Check each crop and line break separately.

| Plan field | Choices | Default |
| --- | --- | --- |
| lang | zh, en | Infer from caption text for legacy edit plans |
| aspect | 16:9, 9:16 | 16:9 |
| width in landscape | 640, 960, 1280, 1920 | 1280 × 720 |
| width in portrait | 360, 540, 720, 1080 | 720 × 1280 |
| max_seconds | Positive total duration in seconds | Set whenever the brief gives a hard limit |

The compositor uses 30 fps, H.264 and stereo AAC. The runtime includes the full measured voice and the silent tail, rounded up to a whole frame. The default tail is 1.8 seconds in previews and 0.72 seconds in new edit plans. Match them explicitly for comparisons. A cap failure calls for recutting the script or shortening an intentional pause. Preserve the final sentence.

## Local checks

Use an unused output directory for each pass. These examples assume a 120-second limit and a Mandarin recording.

~~~sh
python3 -B "$SK/scripts/preview.py" voice --lang zh --aspect 9:16 --tail 1.2 --max-seconds 120 --out board-v1
python3 -B "$SK/scripts/render.py" plan.json --out cut-v1 --check
python3 -B "$SK/scripts/render.py" plan.json --out cut-v1
~~~

The preview reads narration.wav and timing.json from the voice directory. It also accepts --width, --font and --cards. A cards file is a JSON array of one [title, action] pair per take. A v3 English locale such as en-gb maps to en. For old Mandarin timelines without timed captions the preview estimates phrase boundaries from the transcript. Listen and retime them before delivery.

## Example portrait plan

This example assumes a six-second narration. The motion shot needs at least 3.6 seconds. All assets must resolve within the directory containing the plan.

~~~json
{
  "lang": "zh",
  "aspect": "9:16",
  "max_seconds": 120,
  "voice": "voice/narration.wav",
  "tail": 1.2,
  "shots": [
    {"at": 0, "src": "lamp.mp4", "fit": "crop", "focus": [0.61, 0.48], "title": "最后一班岗", "kicker": "苏格兰  /  1900"},
    {"at": 3.6, "src": "map.png", "fit": "contain", "note": "位置示意"}
  ],
  "captions": [[0.4, 1.8, "灯擦得干干净净。"], [1.8, 3.1, "油箱也是满的。"], [3.6, 5.9, "可守灯的人去了哪里？"]]
}
~~~

- A shot with fit set to cover or crop fills the frame without stretching. Its focus is a normalized [x, y] point in the source, measured from the top left. The crop stays centered on that point where possible and clamps at the frame edges. A still can add a zoom such as [1, 1.05].
- A shot with fit set to contain centers the complete source over a darkened, blurred copy. This preserves a map or a group shot. Contained stills remain steady. Use high-contrast text sized for the resulting insert.
- Without fit, an orientation change uses contain. Matching orientations use cover. A square is treated as portrait. Review the first, middle and last frame for moving subjects. Split and reframe the shot when a static focus loses the subject.
- The title and its optional kicker fade in after title_delay seconds, defaulting to 0.32. The note appears at the upper right. Keep the upper left clear for the permanent AI reconstruction disclosure. Only storyboard previews use the storyboard flag. Omit it from final edit plans.

## Typography and review

Mandarin uses a warm white title with a deep red outline. English uses a serif title with a brass rule where a local serif face is available. Both use high-contrast captions. Set CASE_FONT or --font to a local font covering all visible characters if needed. Inspect a test frame for missing glyphs, especially for mixed scripts.

On a 720 × 1280 canvas, keep key text roughly between x=50 and x=615 and avoid the bottom 245 pixels. The captions sit around y=941. Leave room for a three-line block. A 1280 × 720 edit centers captions around y=616 with up to two lines. These are design guides. Platform controls and device crops vary.

Automatic wrapping affects the picture only. The SRT preserves the original words, times and any explicit line breaks. To keep a name or phrase together, add a JSON \n in the caption string. Split long cues at an audible pause and update their timing. Check titles, diagrams, captions, disclosure visibility and the final frame on the target screen. The output directory contains film.mp4, captions.srt and verify.json.
