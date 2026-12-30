"""Offline Mandarin reading for Kokoro. Display text always stays separate."""
import re
import unicodedata
from functools import lru_cache

DIGITS = "零一二三四五六七八九"
HAN = r"[\u3400-\u4dbf\u4e00-\u9fff〇]"
SYLLABLE = re.compile(r"[a-z]+[1-5]|[ ,.?!]")
TONES = (("˧˩˧", "↓"), ("˧˥", "↗"), ("˥˩", "↘"), ("˥", "→"),
         ("ɻ̩", "ɨ"), ("ɹ̩", "ɨ"), ("\u032f", ""))
LETTERS = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", (
    "诶 比 西 迪 伊 艾弗 吉 艾尺 艾 杰 开 艾勒 艾姆 恩 欧 皮 丘 阿尔 艾丝 提 优 维 达布流 艾克斯 歪 泽德"
).split()))
# Common ambiguous words. A take's own pronunciation overrides these defaults.
READINGS = {"银行": "yin2 hang2", "行长": "hang2 zhang3", "行李": "xing2 li5",
            "重新": "chong2 xin1", "重启": "chong2 qi3", "重回": "chong2 hui2",
            "重庆": "chong2 qing4", "相差": "xiang1 cha1", "差值": "cha1 zhi2",
            "还在": "hai2 zai4", "还没": "hai2 mei2", "归还": "gui1 huan2",
            "还钱": "huan2 qian2", "谁": "shei2", "得看": "dei3 kan4"}
PUNCT = str.maketrans({"。": ".", "、": ",", "；": ",", "：": ",", ";": ",",
                      ":": ",", "，": ",", "！": "!", "？": "?", "…": "."})


def digits(s):
    return "".join(DIGITS[int(i)] for i in s)


def cardinal(s):
    """Read integers in groups of four, preserving intervening zeroes."""
    s = s.lstrip("0") or "0"
    if s == "0":
        return "零"
    if len(s) > 16:
        raise ValueError("Use read for integers longer than 16 digits.")
    out = ""
    zero = False
    for i, ch in enumerate(s):
        power = len(s) - 1 - i
        if ch == "0":
            zero = True
        else:
            if zero and out:
                out += "零"
            zero = False
            if not (ch == "1" and power % 4 == 1 and not out):
                out += DIGITS[int(ch)]
            out += ("", "十", "百", "千")[power % 4]
        if power and power % 4 == 0 and s[max(0, i-3):i+1].strip("0"):
            out += ("", "万", "亿", "兆")[power // 4]
            zero = False
    return out


def clock(match):
    h, minute, second = match.groups()
    if int(h) > 23 or int(minute) > 59 or second and int(second) > 59:
        raise ValueError("For non-clock times or durations, specify read.")
    text = cardinal(h) + "点"
    if int(minute) or second is not None:
        text += ("零" if 0 < int(minute) < 10 else "") + cardinal(minute) + "分"
    if second is not None:
        text += ("零" if 0 < int(second) < 10 else "") + cardinal(second) + "秒"
    return text


def normalize(value):
    s = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", value)
    s = unicodedata.normalize("NFKC", s)
    s = re.sub(r"(?<=\d)\s+(?=[年月日号时分秒%])|(?<=[年月])\s+(?=\d)", "", s)
    s = re.sub(r"(?<!\d)(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?!\d)",
               lambda m: f"{m[1]}年{m[2]}月{m[3]}日", s)
    s = re.sub(r"(?<!\d)(\d{4})(?=年)", lambda m: digits(m[1]), s)
    s = re.sub(r"(?<!\d)(\d{1,2})(?=[月日])", lambda m: cardinal(m[1]), s)
    s = re.sub(r"(?<!\d)(\d{1,2}):(\d{2})(?::(\d{2}))?(?!\d)", clock, s)
    def code(m):
        prefix = "".join(LETTERS[c] for c in m[1])
        if m[1] == "MH":
            prefix = "" if m.string[:m.start()].rstrip().endswith("马航") else "马航"
        return prefix + digits(m[2])
    s = re.sub(r"(?<![A-Za-z])([A-Z]{2})[ -]?(\d{1,5})(?![A-Za-z\d])", code, s)
    s = re.sub(r"(?<![a-zA-Z])[A-Z]{1,6}(?![a-zA-Z])",
               lambda m: "".join(LETTERS[ch] for ch in m[0]), s)
    def number(m):
        before, frac, percent = m.groups()
        if (before.startswith("0") and len(before) > 1) or m.string[:m.start()].endswith(("编号", "航班号", "房号")):
            whole = digits(before)
        else:
            whole = cardinal(before)
        return ("百分之" if percent else "") + whole + ("点" + digits(frac) if frac else "")
    s = re.sub(r"(\d+)(?:\.(\d+))?(%)?", number, s)
    s = re.sub(r"[\s“”‘’\"'「」『』《》]", "", s)
    s = re.sub(r"[()【】\[\]—·]", ",", s).translate(PUNCT)
    s = re.sub(r"[,]+", ",", s).strip(",")
    s = re.sub(r"[.]{2,}", ".", s)
    if not re.fullmatch(r"(?:" + HAN + "|[,.?!])+", s) or not re.search(HAN, s):
        raise ValueError("Unclear Mandarin pronunciation. Set read to the spoken Chinese text.")
    return s


def tokens(phonetic, count):
    if not isinstance(phonetic, str):
        raise ValueError("Expected numbered pinyin such as hang2 zhang3.")
    s = phonetic.lower().replace("ü", "v").replace("u:", "v").translate(PUNCT)
    items = SYLLABLE.findall(s)
    if "".join(items) != s or sum(item[-1].isdigit() for item in items) != count:
        raise ValueError(f"Expected one tone-numbered syllable per spoken character ({count}).")
    return items


def prepare(read, override=None):
    """Return normalized speech, editable pinyin and Kokoro phonemes."""
    s = normalize(read)
    if isinstance(override, str):
        seq = tokens(override, len(re.findall(HAN, s)))
    else:
        from pypinyin import Style, lazy_pinyin
        seq = lazy_pinyin(s, style=Style.TONE3, neutral_tone_with_five=True,
                          tone_sandhi=True, errors=lambda x: list(x))
        if len(seq) != len(s):
            raise ValueError("Ambiguous reading. Provide full pinyin.")
        for mapping in (READINGS, override if override is not None else {}):
            if not isinstance(mapping, dict):
                raise ValueError("pinyin must be a string or a dictionary of Chinese phrases.")
            for key, sound in mapping.items():
                if not re.fullmatch(HAN + "+", key) or (mapping is not READINGS and key not in s):
                    raise ValueError(f"Pronunciation key {key!r} must match the spoken Chinese.")
                repl = [t for t in tokens(sound, len(key)) if t[-1].isdigit()]
                for match in re.finditer(key, s):
                    seq[match.start():match.end()] = repl
        seq = tokens("".join(seq), len(re.findall(HAN, s)))
    ipa = "".join(as_ipa(p) if p[-1].isdigit() else p for p in seq)
    for before, after in TONES:
        ipa = ipa.replace(before, after)
    return s, "".join(seq), ipa


@lru_cache(maxsize=4096)
def as_ipa(token):
    from misaki.transcription import pinyin_to_ipa
    try:
        return "".join(pinyin_to_ipa(token)[0])
    except Exception as exc:
        raise ValueError(f"Unrecognized pinyin {token!r}. Check the pronunciation.") from exc
