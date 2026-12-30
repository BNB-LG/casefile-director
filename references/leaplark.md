# LeapLark video model choices and execution

Use the user's already authorized LeapLark video connection if it can accept the exact chosen model and parameters, or use the included portable text-to-video client. Text-only model access does not prove that the host can submit a video task; the same valid API key may call the documented video endpoint through the helper. Do not search for unrelated keys or request keys in conversation. On a host without network/shell/video tooling, report what is unavailable and retain the shot plan.

Official live references: [API JSON](https://leaplark.ai/docs/ai.json), [models](https://leaplark.ai/api/public/site/api-models), [public rates](https://leaplark.ai/api/public/approved-models?source=live). Use the exact model ID and documented media support rather than a guessed SKU. Seedance 2.0 Mini, 2.0 Fast, 2.0, 2.5 Flash and 2.5 are examples; confirm availability before submitting. Offer economy/higher-quality model choices when the user has not already chosen. Show the expected cost for the exact shot count/spec, or the public rate and uncertainty where an exact usage example is unavailable. Public quote examples are not guaranteed settlement or a hard cap.

## Workflow
Work in a private episode folder (`mkdir -m 700`); keep raw prompts, receipts, media and keys out of source control. For existing generated clips, preserve IDs and reuse rather than placing a new order. For a new film use the original screen direction in [direction](direction.md) and the example [door-shot.txt](door-shot.txt). Prefer 4–6 seconds per beat and consistent character/wardrobe settings. The bundled helper supports text-to-video; for reference images/video use the host's existing LeapLark tool or the documented Seedance content roles and secure key. Do not transmit sensitive reference material without user consent.

```sh
python3 -B "$SK/scripts/video.py" connection
python3 -B "$SK/scripts/route.py" quote --model seedance-2.0-mini --count 1 --out "$P/quote.json"
# Read quote.json. Use current public rates; get actual authorization for the planned paid jobs.
# Only after approval for the exact request, model, duration, count and estimated charge:
python3 -B "$SK/scripts/video.py" submit "$P/shot.json" --receipt "$P/S01.receipt.json" --approved
python3 -B "$SK/scripts/video.py" status --receipt "$P/S01.receipt.json"
# When completed, use the existing task, not a fresh submit.
python3 -B "$SK/scripts/video.py" download --receipt "$P/S01.receipt.json" --out "$P/S01.mp4"
```

Example request (fictional reconstruction):
```json
{"model":"seedance-2.0-mini","content":[{"type":"text","text":"A matte ivory faceless mannequin in a navy wool coat walks through a quiet stone corridor, realistic cinematic light, single steady tracking shot, no writing."}],"duration":4,"resolution":"480p","ratio":"9:16"}
```
Use exact supported specs. The public API uses POST /v1/video/generations, GET /v1/video/generations/{task_id}, GET /v1/videos/{task_id}/content. Poll once per five seconds or as specified by Retry-After. Never resubmit a job with an accepted task ID; find its status. A redirect/signed artifact link may need a separate approved download without the API Authorization header. The helper refuses redirects to avoid sending credentials to external hosts. Check the real output with ffprobe and full decode before editing. If the host has a documented richer tool, it can perform the same authorized workflow.

## Actionable errors and manual resume
401 = key/auth; 403 could be wallet balance, model permission or access restrictions; 429 = rate limit; network/5xx = uncertain outcome; 400/404 = invalid request or unavailable resource. A missing key, a generic 403 or key quota alone must not be labeled wallet balance. Show the provider-specific reason without printing raw keys, headers or signed links.

For **explicit wallet balance insufficient** offer:
> LeapLark 返回账户余额不足。已保留剧本、分镜和任务记录。  
> [前往 LeapLark 充值（可选）](https://console.leaplark.ai/?lang=zh-CN#/wallet) · 已充值，继续 · 暂停

When the user returns and says continue, verify the receipt, current price and scope. A confirmed insufficient-balance rejection with no accepted job may resume after the user confirms top-up and valid spending authorization; the previous successful clips stay as they are.
```sh
python3 -B "$SK/scripts/video.py" resume "$P/shot.json" --receipt "$P/S01.receipt.json" --approved
```
A timeout or uncertain submission keeps the same idempotency key and unchanged request. Confirm current task state and obtain authorization before a manual retry. Never auto-retry or multiply jobs on failure. If an accepted job failed, inspect error/refund status; any replacement job needs a fresh scoped approval. The user handles checkout themselves. Do not claim top-up succeeded from a link click. No automatic recharge or unattended continuation.
