#!/usr/bin/env python3
"""Prepare local copy and chapter sheets for a finished film. Never posts anything."""
import argparse
import base64
import hashlib
import html
import ipaddress
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import unquote, urlsplit

PLATFORMS = {
    "generic": ("Short caption", "通用短文案"), "tiktok": ("TikTok", "TikTok"),
    "douyin": ("Douyin", "抖音"), "xiaohongshu": ("Xiaohongshu", "小红书"),
    "wechat": ("WeChat Channels", "微信视频号"), "bilibili": ("Bilibili", "哔哩哔哩"),
    "youtube": ("YouTube", "YouTube"), "reels": ("Instagram Reels", "Instagram Reels"),
    "facebook": ("Facebook", "Facebook"), "x": ("X", "X"), "threads": ("Threads", "Threads"),
}
LANGUAGES = {"en": ("English", "英语"), "zh": ("Mandarin", "普通话")}
TIME = r"(\d{2,}):([0-5]\d):([0-5]\d)[,.](\d{3})"
# Reject common credential forms before any author text enters the shareable files.
PRIVATE = re.compile(
    r"(?i)(?:\b(?:bearer|basic)\s+[\w./+_=-]{10,}|\b(?:sk-|gh[pousr]_|github_pat_|xox[baprs]-)[\w-]{8,}"
    r"|(?:api[_ -]?key|secret|password|access[_-]?token|signature|authorization|cookie|token|credential)\s*[:=]"
    r"|-----BEGIN [\w ]*PRIVATE KEY|(?:/Users/|/home/|[a-z]:[\\/]Users[\\/]|file://))")
ERROR = "Invalid or sensitive field. Use public copy and clean source URLs only"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def shape(obj, required, optional=()):
    require(isinstance(obj, dict) and set(required) <= set(obj) <= set(required) | set(optional),
            "Check JSON fields against references/social.md")


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate field in the copy JSON")
    return obj


def public(value, field, multiline=False):
    require(isinstance(value, str) and value.strip() and value == value.strip(), ERROR + " · " + field)
    require(all(c.isprintable() or (multiline and c == "\n") for c in value)
            and not PRIVATE.search(unquote(value)), ERROR + " · " + field)
    return value


def source_url(url):
    public(url, "source URL")
    try:
        u = urlsplit(url)
        port = u.port
        host = (u.hostname or "").lower().rstrip(".")
    except ValueError:
        raise ValueError(ERROR + " · source URL") from None
    require(u.scheme == "https" and host and "." in host and not u.username and not u.password
            and "@" not in u.netloc and "\\" not in url and not u.query and not u.fragment
            and not re.search(r"\s", url) and port in (None, 443)
            and not host.endswith((".local", ".lan", ".localhost", ".internal")), ERROR + " · source URL")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return url
    raise ValueError(ERROR + " · source URL")


def number(n, what):
    require(type(n) in (float, int) and math.isfinite(n) and n >= 0, "Invalid " + what)
    return n


def timestamp(s, fraction=False):
    v, ms = divmod(round(s * 1000), 1000)
    mins, sec = divmod(v, 60)
    hrs, mins = divmod(mins, 60)
    txt = (f"{hrs:02}:" if hrs else "") + f"{mins:02}:{sec:02}"
    return txt + (f".{ms:03}".rstrip("0").ljust(3, "0") if fraction else "")


def read_cues(path, duration):
    def sec(t):
        h, m, s, ms = map(int, t)
        return (h * 60 + m) * 60 + s + ms / 1000
    cues = {}
    last = 0
    for block in re.split(r"\n[ \t]*\n+", path.read_text(encoding="utf-8-sig").strip()):
        lines = block.splitlines()
        require(len(lines) >= 3 and lines[0].strip().isdigit(), "Expected numbered SRT cues")
        num = int(lines[0])
        match = re.fullmatch(TIME + r"\s*-->\s*" + TIME, lines[1].strip())
        require(match and num > next(reversed(cues), 0), "Invalid SRT cue order or timestamp")
        start, end = sec(match.groups()[:4]), sec(match.groups()[4:])
        text = " ".join(lines[2:]).strip()
        require(last <= start < end <= duration + .001 and text,
                f"Cue {num} is empty, overlaps or exceeds the video")
        cues[num] = (start, end, text)
        last = end
    return cues


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1048576), b""):
            h.update(b)
    return h.hexdigest()


def execute(args):
    try:
        return subprocess.run(args, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              stdin=subprocess.DEVNULL, timeout=180).stdout
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        raise ValueError("Could not decode the local MP4. Verify the file and FFmpeg installation") from None


def probe(path):
    raw = execute(["ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe", "-f", "mov",
                   "-select_streams", "v:0", "-show_entries", "stream=width,height,duration,start_time",
                   "-of", "json", str(path)])
    streams = json.loads(raw).get("streams", [])
    require(streams and streams[0].get("duration"), "Local MP4 needs a video stream with a duration")
    s = streams[0]
    duration = number(float(s["duration"]), "duration")
    require(duration > 0 and abs(float(s.get("start_time", 0))) < .001,
            "Use a finished MP4 with a zero-based video timeline")
    return duration, s["width"], s["height"]


def frame(path, at):
    # Decode in presentation order. Keep the actual first frame at or after the chosen time.
    # showinfo avoids calculating a frame number from an average rate on variable-rate files.
    command = ["ffmpeg", "-nostdin", "-v", "info", "-protocol_whitelist", "file,pipe", "-f", "mov",
               "-i", str(path), "-map", "0:v:0", "-an", "-sn", "-dn", "-map_metadata", "-1",
               "-vf", f"select=gte(t\\,{at:.3f}),showinfo", "-frames:v", "1", "-q:v", "2",
               "-f", "image2pipe", "-vcodec", "mjpeg", "pipe:1"]
    try:
        r = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, timeout=180, check=True)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        raise ValueError("Cannot extract cover from this film") from None
    pts = re.search(rb"\[Parsed_showinfo_[^\]]+\]\s+n:\s*0\s+pts:\s*-?\d+\s+pts_time:([\d.eE+-]+)", r.stderr)
    require(pts and r.stdout.startswith(b"\xff\xd8") and r.stdout.endswith(b"\xff\xd9"),
            "No usable frame at the requested time. Pick an earlier time")
    return r.stdout, float(pts.group(1))


def chapters(rows, cues, duration, youtube):
    require(isinstance(rows, list) and rows, "Provide chapter anchors from this film's final SRT")
    result = []
    for i, row in enumerate(rows):
        require(isinstance(row, list) and len(row) == 3, "Chapters need cue, heading and SRT excerpt")
        cue, label, anchor = row
        require(type(cue) is int and cue in cues, f"Missing SRT cue for chapter {i+1}")
        start, _, text = cues[cue]
        require(isinstance(anchor, str) and anchor.strip() and anchor in text,
                f"Wrong cut or excerpt at cue {cue}. Check the final SRT")
        when = math.floor(start) if i else 0
        require(cue == min(cues) if not i else when > result[-1]["seconds"],
                "Start at the first SRT cue and keep chapter times strictly increasing")
        result.append(dict(cue=cue, cue_start=round(start, 3), seconds=when,
                           time=timestamp(when), title=public(label, "chapter title")))
    starts = [item["seconds"] for item in result] + [duration]
    if youtube:
        require(len(result) >= 3 and all(b - a >= 10 for a, b in zip(starts, starts[1:])),
                "YouTube needs at least three chapters, each at least ten seconds including the last")
    return result


def build_post(post, timeline):
    shape(post, ("title", "caption", "tags", "alternative"), ("locked",))
    title = public(post["title"], "title")
    body = public(post["caption"], "caption", True)
    alt = public(post["alternative"], "alternative", True)
    tags = post["tags"]
    require(isinstance(tags, list) and all(isinstance(t, str) and re.fullmatch(r"#[\w]+", t)
            and not PRIVATE.search(t) for t in tags) and len(set(tags)) == len(tags), "Invalid hashtag list")
    locked = post.get("locked", False)
    require(type(locked) is bool, "locked must be true or false")
    body = " ".join([body] + tags)
    if timeline:
        body += "\n\n" + timeline
    combined = title + "\n" + body
    require(alt not in (combined, body, title, post["caption"]), "Write a distinct alternate angle")
    return dict(title=title, body=body, caption=combined, alternative=alt, locked=locked)


def prepare(args):
    for prog in ("ffprobe", "ffmpeg"):
        require(shutil.which(prog), f"Install or locate {prog} first")
    target = args.out.expanduser()
    require(not target.exists() and not target.is_symlink(), "Use a new output directory")
    skill = Path(__file__).resolve().parents[1]
    require(skill not in target.resolve().parents, "Keep review drafts outside the installed skill")
    video, srt, brief = [p.expanduser().resolve() for p in (args.video, args.srt, args.copy)]
    require(all(p.is_file() for p in (video, srt, brief)) and video.suffix.lower() == ".mp4"
            and srt.suffix.lower() == ".srt", "Provide a local MP4, SRT and JSON copy brief")
    data = json.loads(brief.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    shape(data, ("language", "disclosure", "facts", "sources", "chapters", "covers", "posts"),
          ("copy_language", "youtube_chapters"))
    lang = data["language"]
    loc = data.get("copy_language", lang)
    require(lang in LANGUAGES and loc in LANGUAGES, "Use en or zh for language and copy_language")
    ui = args.ui or loc
    duration, width, height = probe(video)
    cues = read_cues(srt, duration)
    posts = data["posts"]
    require(isinstance(posts, dict) and posts and set(posts) <= PLATFORMS.keys(), "Unknown or missing platform")
    selected = args.platforms or list(posts)
    require(set(selected) <= posts.keys() and len(set(selected)) == len(selected),
            "Provide one original draft for every requested platform")
    use_yt = data.get("youtube_chapters", width > height)
    require(type(use_yt) is bool, "youtube_chapters must be true or false")
    use_yt = (use_yt and "youtube" in selected and isinstance(posts["youtube"], dict)
              and not posts["youtube"].get("locked"))
    chapter_data = chapters(data["chapters"], cues, duration, use_yt)
    timeline = "\n".join(f"{r['time']} {r['title']}" for r in chapter_data)
    sources = data["sources"]
    require(isinstance(sources, list) and sources and all(isinstance(s, list) and len(s) == 2
            for s in sources), "Provide source label and canonical HTTPS URL pairs")
    sources = [[public(t, "source name"), source_url(u)] for t, u in sources]
    disclosure = public(data["disclosure"], "AI disclosure")
    facts = public(data["facts"], "fact note", True)
    drafts = {p: build_post(posts[p], timeline if p == "youtube" and use_yt else "") for p in selected}
    files = {"chapters.txt": timeline + "\n"}
    for key, p in drafts.items():
        for field in ("title", "body", "caption", "alternative"):
            files[f"{key}/{field}.txt"] = p[field] + "\n"
    choices = data["covers"]
    require(isinstance(choices, list) and len(choices) == 3, "Pick exactly three cover times, best first")
    covers = []
    for i, row in enumerate(choices, 1):
        require(isinstance(row, list) and len(row) == 2, "Each cover needs seconds and a reason")
        at = number(row[0], "cover time")
        reason = public(row[1], "cover note")
        require(round(at, 3) == at and at < duration, "Use milliseconds or whole seconds inside the film")
        pic, actual = frame(video, at)
        require(not any(c["frame_seconds"] == actual or files[c["file"]] == pic for c in covers),
                "Choose three different frames")
        name = f"covers/{i:02d}.jpg"
        files[name] = pic
        covers.append(dict(file=name, requested_seconds=at, frame_seconds=actual, reason=reason,
                           recommended=i == 1, sha256=hashlib.sha256(pic).hexdigest()))
    info = dict(status="local_draft", language=lang, copy_language=loc, width=width, height=height,
                video_seconds=duration, video_sha256=digest(video), srt_sha256=digest(srt),
                cue_count=len(cues), disclosure=disclosure, facts=facts, sources=sources,
                covers=covers, chapters=chapter_data, posts=drafts)
    files["manifest.json"] = json.dumps(info, ensure_ascii=False, indent=2) + "\n"
    label = ("Offline draft · Set the native AI label before posting, where available."
             if ui == "en" else "离线草稿 · 发布时请按平台要求主动声明 AI 生成内容。")
    files["review.txt"] = "\n\n".join([label, disclosure, facts] + [t+"\n"+u for t,u in sources]) + "\n"
    files["index.html"] = preview(info, files, ui)
    # Validate and render in memory before reserving a new directory. No in-place updates.
    target.mkdir(parents=True, exist_ok=False)
    for key, value in files.items():
        dest = target / key
        dest.parent.mkdir(exist_ok=True)
        with dest.open("xb") as f:
            f.write(value if isinstance(value, bytes) else value.encode("utf-8"))
    print(("Local drafts ready" if ui == "en" else "离线草稿已完成") +
          f" · {len(drafts)} / {len(chapter_data)} · {target/'index.html'}")


def preview(info, files, ui):
    zh = ui == "zh"
    def tr(en, cn):
        return cn if zh else en
    esc = html.escape

    def copy(label, text):
        return ('<div class="copy"><button type="button">' + label + '</button>'
                '<textarea readonly hidden aria-label="' + label + '">' + esc(text) + '</textarea></div>')

    languages = LANGUAGES[info["language"]][zh] + " / " + LANGUAGES[info["copy_language"]][zh]
    buttons, entries, pics = [], [], []
    for key, post in info["posts"].items():
        name = PLATFORMS[key][zh]
        buttons.append('<button type="button">' + name + '</button>')
        locked = tr("Confirmed wording", "已确认文案") if post["locked"] else tr("Suggested copy", "推荐文案")
        hint = ""
        if key == "douyin":
            hint = tr("Check generated headings against the chapter sheet in the native editor.",
                      "在平台章节编辑器中核对自动生成的节点，也可照下方时间表手填。")
        elif key == "youtube" and "\n\n"+files["chapters.txt"].strip() in post["body"]:
            hint = tr("Chapter times are included in the description.", "说明中已附本版章节时间。")
        entries.append(
            '<article><small>'+name+'　·　'+locked+'</small><h1>'+esc(post["title"])+'</h1><p>'+
            esc(post["body"])+'</p><div class="actions">'+
            copy(tr("Copy post", "复制整条"), post["caption"]) +
            copy(tr("Title", "复制标题"), post["title"]) + copy(tr("Body", "复制正文"), post["body"]) +
            '</div><aside>'+hint+'</aside><details><summary>'+tr("Alternate draft", "备选文案")+
            '</summary><p>'+esc(post["alternative"])+'</p>'+copy(tr("Copy alternate", "复制备选"), post["alternative"])+
            '</details></article>')
    for i, c in enumerate(info["covers"]):
        label = tr("First choice", "推荐") if i == 0 else tr("Option", "候选") + f" {i+1}"
        src = base64.b64encode(files[c["file"]]).decode("ascii")
        pics.append(f'<button type="button"><img alt="{esc(c["reason"])}" src="data:image/jpeg;base64,{src}">'
                    f'<b>{label}</b><span>{timestamp(c["requested_seconds"],True)}</span></button>')
    title = tr("Social drafts", "发布文案")
    data = (f'{info["width"]} × {info["height"]}　·　{timestamp(info["video_seconds"],True)}'
            '　·　'+tr("Film / copy", "原片 / 文案")+'　'+languages)
    return f"""<!doctype html>
<html lang="{ui}"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<style>{STYLE}</style></head>
<body data-done="{tr('Copied','已复制')}" data-manual="{tr('Select and copy below','请手动复制下方文字')}">
<main><header><strong>CASEFILE <i> / </i> {title}</strong><span>{tr("Private review · Unpublished","仅供本地审阅 · 未发布")}</span></header>
<nav>{''.join(buttons)}</nav>
<div class="spread"><figure><img id="hero" hidden alt=""><figcaption id="reason"></figcaption>
<div class="picks">{''.join(pics)}</div><aside>{data}</aside></figure><div>{''.join(entries)}</div></div>
<div class="spread foot"><section><h2>{tr("Chapters","本版章节")}</h2><pre>{esc(files["chapters.txt"])}</pre>
{copy(tr('Copy timestamps','复制时间轴'),files['chapters.txt'].strip())}</section>
<section><h2>{tr("Before posting","发布前核对")}</h2><p>{esc(files["review.txt"].splitlines()[0])}</p>
<p>{esc(info["disclosure"])}</p>{copy(tr('Copy disclosure','复制 AI 声明'),info['disclosure'])}
<p>{esc(info["facts"])}</p><details><summary>{tr("Sources","事实来源")}</summary>
{''.join('<p>'+esc(t)+'<br><small>'+esc(u)+'</small></p>' for t,u in info['sources'])}</details></section></div>
</main><script>{SCRIPT}</script></body></html>"""


STYLE = """
*{box-sizing:border-box} [hidden]{display:none!important}
body{background:#121e1c;color:#f8f2e7;font:16px/1.55 system-ui,sans-serif;margin:0}
main{max-width:1240px;padding:3vw 5vw;margin:auto}
header,nav,.actions,.picks{display:flex;flex-wrap:wrap;gap:10px;align-items:center}
header{justify-content:space-between;border-bottom:1px solid #56635b;padding-bottom:18px}
header strong,h1,h2{font:normal 26px/1.22 Georgia,"Songti SC",serif;letter-spacing:.01em}
i{color:#83948b;margin:0 12px}nav{margin:29px 0}
button,textarea{font:inherit;color:inherit;border-radius:6px}
button{border:1px solid #485f53;background:#1b2d28;cursor:pointer;padding:9px 14px;font-size:14px}
button:hover,button:focus-visible,summary:hover{border-color:#edc998;color:#edc998}
nav button[aria-pressed=true],.actions .copy:first-child button{color:#172a24;background:#edc998}
.spread{display:grid;grid-template-columns:1fr 1fr;gap:5%;align-items:start}
figure,article,section,.spread>div{min-width:0;margin:0;overflow-wrap:anywhere}
#hero{width:100%;max-height:52vh;object-fit:contain;border-radius:9px;background:#071111}
.picks{flex-wrap:nowrap;align-items:stretch;margin:14px 0}
.picks button{width:33%;padding:5px;flex:1 1 0;min-width:0;overflow-wrap:anywhere}
.picks img{width:100%;max-height:13vh;object-fit:contain;border-radius:3px;display:block;margin-bottom:6px}
.picks button[aria-pressed=true]{border-color:#edc998;color:#edc998}
.picks span{display:block;font:12px/1.6 ui-monospace,monospace}
h1{font-size:clamp(26px,3.1vw,43px);margin:10px 0 17px}h2{margin:0 0 18px}
p{white-space:pre-wrap;line-height:1.7}small,summary{color:#edc998;font-size:14px}
header span,figcaption,aside{font-size:14px;color:#beccc3}aside{margin-top:15px}
details,.foot{border-top:1px solid #435b52;margin-top:27px;padding-top:21px}
summary{cursor:pointer}textarea{display:block;background:#0d1511;width:100%;min-height:8em;padding:8px}
pre{font:14px/1.85 ui-monospace,monospace;white-space:pre-wrap}
@media(max-width:780px){main{padding:23px}.spread{display:flex;flex-direction:column;gap:26px}.spread>*{width:100%}button{padding:8px 10px}nav{gap:6px}}
"""
SCRIPT = """
const nav = [...document.querySelectorAll('nav button')], posts = [...document.querySelectorAll('article')];
const picks = [...document.querySelectorAll('.picks button')], hero = document.querySelector('#hero');
function select(group, fn) {
  group.forEach((b,i) => b.addEventListener('click', () => {
    group.forEach(v => v.setAttribute('aria-pressed', String(b === v)));
    fn(i,b);
  }));
  group[0].click();
}
select(nav, i => posts.forEach((el,j) => el.hidden = i !== j));
select(picks, (_,b) => {
  const im = b.querySelector('img');
  hero.src = im.src; hero.alt = im.alt; hero.hidden = false;
  document.querySelector('#reason').textContent = b.querySelector('span').textContent + '  ·  ' + im.alt;
});
document.querySelectorAll('.copy button').forEach(b => b.addEventListener('click', async () => {
  const field = b.nextElementSibling, label = b.textContent;
  try {
    await navigator.clipboard.writeText(field.value);
    b.textContent = document.body.dataset.done;
    setTimeout(() => b.textContent = label, 1200);
  } catch {
    field.hidden = false; field.select(); b.textContent = document.body.dataset.manual;
  }
}));
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("video", "srt", "copy", "out"):
        parser.add_argument("--"+option, type=Path, required=True)
    parser.add_argument("--platforms", nargs="+", choices=tuple(PLATFORMS),
                        help="Subset of the drafted posts. Default exports all drafts in the brief.")
    parser.add_argument("--ui", choices=tuple(LANGUAGES), help="Preview interface only")
    args = parser.parse_args()
    try:
        prepare(args)
    except (OSError, UnicodeError, TypeError, OverflowError, RecursionError, json.JSONDecodeError):
        parser.exit(1, "Check readable local inputs, UTF-8 JSON, and a fresh writable output path.\n")
    except ValueError as err:
        parser.exit(1, "Social draft failed · " + str(err) + "\n")


if __name__ == "__main__":
    main()
