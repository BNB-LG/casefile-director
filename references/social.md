# Social copy for a finished cut

Use this route for titles, captions, chapters, cover choices, a posting kit, or an existing film the user wants to share. Work locally on the requested version. Skip model selection, generation, billing, credential checks and account access. Keep approval to post separate from approval of wording, a cover, a film or production costs.

## Editorial pass

1. Locate the final MP4, matching numbered SRT and verified source notes. Check the spoken language, running time, opening, turns and closing line. If the SRT is missing, recover the matching final timeline from that edit when possible. Draft the copy even when exact chapter timing is still blocked. Never invent timestamps.
2. Write in the requested copy language, otherwise the film language. Use the conversation language for the review interface. Deliver just the named platforms. If none is named, offer one `generic` post. Use separate runs for separate cuts. A translated caption can reuse the same film and SRT.
3. **The agent writes the text.** Pick a concrete detail that the film actually shows or the record supports. Draft a short title, one sentence that adds information, and usually zero to three relevant tags. Give one complete alternative built around a different detail. Read the combined caption aloud. Remove filler, duplicate facts, unearned certainty, invented motives, first-person memories and claims of exclusive footage. Keep victims and families in mind. Avoid gore, sensational speculation, invented dialogue and spoilers in chapter titles.
4. Preserve any explicitly confirmed wording, punctuation, tags and frame choice. Mark confirmed wording with `locked` and compare the exported text with the approved original. Never silently append a disclaimer to approved copy. Supply the AI disclosure separately and flag any platform requirements for review.
5. Pick three visually distinct moments from this cut. Put the strongest choice first. Look for one readable action, clean framing and room for the app interface. Avoid blinks, transitions, illegible captions and misleading evidence. Inspect all three JPEGs after extraction. Retain the original composition and any existing disclosures. If an app offers only a timeline picker, give the time to scrub to.
6. Name the story turns in the order of the final SRT. Use a literal excerpt from the cue that begins each turn. Review each transition against the film and adjust the cue when the picture and narration change at different times.

### Shape each draft for its destination

These are editorial suggestions. Platform interfaces, eligibility and limits can change. Write a fresh angle for each requested destination.

| JSON key | Destination | Example opening or focus |
| --- | --- | --- |
| `tiktok` | TikTok | Elisa Lam’s Next Stop — one concrete line below the title |
| `douyin` | 抖音 | 电梯录像公开前，寻人消息里就提到了那座海边小城。 |
| `xiaohongshu` | 小红书 | 蓝可儿行程里的一座海边小城 — lead with the itinerary |
| `wechat` | 微信视频号 | 她每天都给爸妈打电话。后来，电话停了。 |
| `bilibili` | Bilibili | 蓝可儿案时间线｜电梯镜头能看到哪里？ |
| `youtube` | YouTube | Elisa Lam and the Limits of the Elevator Video — use the case name and explain the evidence |
| `reels` | Instagram Reels | Elisa steps out. The camera stays behind. |
| `facebook` | Facebook | Introduce Elisa’s California trip and the calls home before the search. |
| `x` | X | A single observation about the narrow view of the corridor. |
| `threads` | Threads | Where was Elisa Lam headed next? Mention the family’s travel information. |

## Write a local UTF-8 brief

The agent prepares this file in the project. The user can request the whole workflow in natural language. This compact example fits one specific English cut. Replace every film-specific field when the edit changes.

```json
{
  "language": "en",
  "copy_language": "en",
  "disclosure": "AI reconstructions and synthetic narration. Scenes are illustrative.",
  "facts": "The coroner ruled an accidental drowning. The exact route to the roof remains unclear.",
  "sources": [
    ["LAist · Travel plans", "https://laist.com/news/police-public-safety/police-say-disappearence-of-young-c"],
    ["Los Angeles Times · Coroner", "https://www.latimes.com/local/lanow/la-me-ln-elisa-lam-coroner-death-20130621-story.html"]
  ],
  "covers": [
    [69.26, "The doorway frames the traveller in red."],
    [20.2, "A bus puts the focus on the trip."],
    [141.62, "The coastline recalls her destination."]
  ],
  "chapters": [
    [1, "The call that never came", "Before the world saw the elevator video,"],
    [25, "The missing person appeal", "On February the sixth,"],
    [34, "What the camera could see", "On February thirteenth,"],
    [62, "The coroner’s finding", "In June, the Los Angeles County coroner"]
  ],
  "posts": {
    "tiktok": {
      "title": "Elisa Lam’s Next Stop",
      "caption": "She never made it to Santa Cruz.",
      "tags": ["#ElisaLam", "#MiniDocumentary"],
      "alternative": "Before the elevator video, there was a missed call home. #ElisaLam",
      "locked": true
    }
  }
}
```

- `language` is the spoken language, `en` or `zh`. Optional `copy_language` defaults to it. Write the disclosure, fact note, cover reasons and chapter headings in the copy language. Record real production methods and the boundary between verified findings and open questions.
- Use only public source labels and canonical HTTPS links without query strings, fragments, credentials or tracking data. Review the text for personal details and secrets. The helper rejects common credential patterns. It cannot certify privacy or verify facts.
- Each post has the four text and tag fields above. Use `[]` for no tags. Combined copy puts the title on line one, then the caption and space-separated tags. The alternative is a standalone post. Optional `locked` preserves the main wording by suppressing automatic chapter insertion. Set it only for an approved draft.
- Cover seconds accept up to three decimals. The helper takes the first presented frame at or after each time. It writes full-frame JPEGs without layout changes, cropping, retouching, titles or added graphics. JPEG compression and frame timing can affect the result. The manifest records requested and decoded times.
- Each chapter uses the SRT number, heading and exact excerpt in the **original subtitle language**. Join wrapped cue lines with one space. Start with the first cue. The first chapter starts at 00:00. Later starts use the whole second at or before the cue. For example, the Mandarin cut uses `[30, "电梯镜头的边界", "到了2月中旬"]` at 00:57 while the English cut uses cue 34 at 00:59.
- For ordinary landscape YouTube posts the main description includes the chapter list. Use three or more increasing starts with at least ten seconds per chapter including the last. Set optional top-level `"youtube_chapters": false` for Shorts or a separate sheet, or `true` for an eligible non-landscape upload. Check [YouTube’s chapter guidance](https://support.google.com/youtube/answer/9884579). On Douyin, compare any suggested chapter headings with the sheet or add them manually where available. Account tools may vary. Captions transcribe speech. Viewer summaries and chapter navigation serve separate purposes.

## Export and verify

Use Python 3.9+, FFmpeg and ffprobe. Set `SK` to the skill directory. Run from the project with a fresh output directory.

```sh
python3 -B "$SK/scripts/social.py" --video final/film.mp4 \
  --srt final/captions.srt --copy social.json --out social-v1 --ui zh
```

Omit `--ui` to follow the copy language. Optional `--platforms tiktok youtube` selects a subset already written in the brief. Omit it to export every drafted platform. Each run validates the zero-based video stream, cue bounds and order, chapter anchors and frame selection. It cannot check speech sync by ear. Scrub the actual cut and check each transition. Give revisions a fresh path and keep the prior review intact.

- Open `index.html` locally. It embeds the three frames. Select a platform, switch covers, expand the alternative or copy individual fields. If clipboard access is blocked, select the text manually.
- `<platform>/caption.txt` is the combined post. `title.txt` and `body.txt` fit separate fields. `alternative.txt` is the other angle. `chapters.txt` belongs to this cut. `covers/01.jpg` is the recommendation.
- `review.txt` keeps the AI disclosure, facts and sources together. `manifest.json` records the drafts, dimensions, timestamps and SHA-256 fingerprints. The helper makes no network requests, edits no film and publishes nothing.

Lead with the recommended copy, one cover and its time, then link the preview and files. State that the draft is unpublished. Remind the user to apply the native AI label where required, check the app’s final crop and verify the public text. Actual posting needs separate authorization.
