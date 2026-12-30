"""Typography shared by the local storyboard and final compositor."""
import re
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SIZES = {'16:9': (1280, 640, 960, 1920), '9:16': (720, 360, 540, 1080)}
CJK = re.compile(r'[\u3400-\u9fff\uf900-\ufaff]')
FONTS = {
    'zh': [('/System/Library/Fonts/Hiragino Sans GB.ttc', 2),
           ('/System/Library/Fonts/STHeiti Medium.ttc', 1),
           ('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 2),
           ('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', 2),
           ('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 0),
           ('C:/Windows/Fonts/msyhbd.ttc', 0)],
    'en': [('/System/Library/Fonts/Avenir Next.ttc', 2),
           ('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 0),
           ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 0),
           ('/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf', 0),
           ('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf', 0),
           ('/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf', 0),
           ('C:/Windows/Fonts/arialbd.ttf', 0), ('C:/Windows/Fonts/segoeuib.ttf', 0)],
    'serif': [('/System/Library/Fonts/Supplemental/Baskerville.ttc', 4),
              ('/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf', 0),
              ('C:/Windows/Fonts/georgia.ttf', 0)]
}


def language(tag, texts):
    if tag is None:
        return 'zh' if any(CJK.search(t) for t in texts) else 'en'
    if tag not in ('zh', 'en'):
        raise ValueError('Use lang zh or en.')
    return tag


def face_for(kind, override=None):
    candidates = [(override, 0)] if override else FONTS[kind]
    for name, idx in candidates:
        path = Path(name).expanduser()
        if not path.is_file():
            continue
        try:
            font = ImageFont.truetype(str(path), 32, index=idx)
        except OSError:
            continue
        if kind == 'zh' and bytes(font.getmask('案')) == bytes(font.getmask('证')):
            continue
        return str(path), idx
    if kind != 'serif':
        raise ValueError(f'Set --font or CASE_FONT to an installed font supporting {kind}.')


def wrapped(text, font, limit, count):
    """Prefer balanced lines at spaces, natural punctuation and Chinese boundaries."""
    if font.getlength(text) <= limit:
        return (text,)
    if count == 1 or font.getlength(text) > limit * count + count * font.size:
        return None
    breaks = [0]
    for i in range(1, len(text)):
        a, b = text[i - 1:i + 1]
        if a in '（【《“‘「『(' or b in '、，。！？：；】）》”’」』…,.?!:;)%％':
            continue
        if not b.isspace() and (a.isspace() or CJK.match(a) or CJK.match(b)
                                or a in '、，。！？：；）》”’—'):
            breaks.append(i)
    breaks.append(len(text))

    @lru_cache(None)
    def width(i, j):
        return font.getlength(text[i:j].strip())

    @lru_cache(None)
    def best(i, n):
        if n == 1:
            return (0, (text[i:].strip(),)) if width(i, len(text)) <= limit else None
        target = width(i, len(text)) / n
        if target > limit + font.size:
            return None
        choice = None
        for j in breaks[1:-1]:
            if j <= i:
                continue
            w = width(i, j)
            if w > limit:
                break
            tail = best(j, n - 1)
            if not tail:
                continue
            first = text[i:j].strip()
            score = tail[0] + ((w - target) / limit)**2
            if first.endswith(tuple('，。！？；：、,.!?:;')):
                score -= .093
            if text[j] == first[-1] and CJK.match(text[j]):
                score += .12
            if first.lower().split()[-1] in ('a', 'an', 'the', 'of', 'to', 'for', 'in', 'and'):
                score += .05
            if not choice or score < choice[0]:
                choice = score, (first,) + tail[1]
        return choice

    for n in range(2, count + 1):
        choice = best(0, n)
        if choice:
            return choice[1]


class Layout:
    def __init__(self, lang, aspect, width=None, font=None, storyboard=False):
        self.lang = lang
        self.zh = lang == 'zh'
        if aspect not in SIZES:
            raise ValueError('Use aspect 16:9 or 9:16.')
        self.vertical = aspect == '9:16'
        self.w = width if width is not None else SIZES[aspect][0]
        if type(self.w) is not int or self.w not in SIZES[aspect]:
            raise ValueError(f'Allowed {aspect} widths are {SIZES[aspect]}.')
        self.h = self.w * 16 // 9 if self.vertical else self.w * 9 // 16
        self.face = face_for(lang, font)
        self.serif = self.face if self.zh or font else face_for('serif') or self.face
        if type(storyboard) is not bool:
            raise ValueError('storyboard must be a boolean.')
        if self.zh:
            self.badge = '分镜预览' if storyboard else 'AI 情景还原'
        else:
            self.badge = 'STORYBOARD' if storyboard else 'AI RECONSTRUCTION'
        self.shade = Image.new('RGBA', (self.w, self.h))
        d = ImageDraw.Draw(self.shade)
        for y in range(self.h):
            start = .635 if self.vertical else .675
            opacity = round(155 * max(0, (y / self.h - start) / (1 - start))**.75)
            d.line((0, y, self.w, y), fill=(3, 9, 15, opacity))

    def px(self, size):
        return max(1, round(size * min(self.w, self.h) / 720))

    @lru_cache(96)
    def font(self, size, serif=False):
        path, idx = self.serif if serif else self.face
        return ImageFont.truetype(path, self.px(size), index=idx)

    @lru_cache(800)
    def fit(self, text, size, minimum, fraction, count=1, serif=False):
        if not isinstance(text, str) or not text.strip() or len(text) > 512:
            raise ValueError('Use nonempty text up to 512 characters per field.')
        parts = text.split('\n')
        if any(not line.strip() or line.splitlines() != [line] for line in parts) or len(parts) > count:
            raise ValueError('Remove blank lines or extra manual line breaks.')
        if not self.zh and CJK.search(text):
            f = self.font(size, serif)
            if bytes(f.getmask('案')) == bytes(f.getmask('证')):
                raise ValueError('For mixed scripts, set --font to a CJK font supporting both languages.')
        for i in range(size, minimum - 1, -1):
            font = self.font(i, serif)
            if len(parts) > 1:
                if max(map(font.getlength, parts)) <= self.w * fraction:
                    return font, tuple(line.strip() for line in parts)
            else:
                lines = wrapped(text.strip(), font, self.w * fraction, count)
                if lines:
                    return font, lines
        raise ValueError('Shorten or split this text for the selected format. ' + text[:90])

    def caption(self, text):
        if self.vertical:
            # A small reduction keeps short unpunctuated phrases intact.
            if isinstance(text, str) and '\n' not in text and len(text) <= 64:
                small = 37 if self.zh else 34
                if self.font(small).getlength(text) <= self.w * .79:
                    return self.fit(text, 43 if self.zh else 38, small, .79)
            return self.fit(text, 43 if self.zh else 38, 31 if self.zh else 28, .79, 3)
        return self.fit(text, 50 if self.zh else 41, 36 if self.zh else 31, .865, 2)

    def note(self, text):
        return self.fit(text, 21, 16, .435 if self.vertical else .63, 2 if self.vertical else 1)

    def title(self, text):
        if self.vertical:
            return self.fit(text, 73 if self.zh else 75, 44, .78, 3, True)
        return self.fit(text, 98 if self.zh else 90, 48, .845, 2, True)

    def kicker(self, text):
        return self.fit(text, 22, 16, .78, 2 if self.vertical else 1)

    def overlay(self, shot, text):
        p, v, w, h = self.px, self.vertical, self.w, self.h
        im = self.shade.copy()
        d = ImageDraw.Draw(im)
        x, y = (p(40), p(115)) if v else (p(40), p(45))
        badge = self.font(22 if self.zh else 17)
        d.text((x, y), self.badge, font=badge, fill=(252, 251, 246, 230),
               stroke_width=p(1), stroke_fill=(0, 0, 0, 150), anchor='lm')
        if 'note' in shot:
            fn, lines = self.note(shot['note'])
            right = w - p(108 if v else 48)
            left = right - round(max(map(fn.getlength, lines))) - p(14)
            spacing = round(fn.size * 1.25)
            bottom = y + spacing * (len(lines) - 1) + p(19)
            d.rectangle((left, y - p(19), right + p(14), bottom), fill=(6, 21, 29, 200))
            d.rectangle((left, y - p(19), left + p(3), bottom), fill='#e7c489')
            for j, line in enumerate(lines):
                d.text((right, y + j * spacing), line, font=fn, fill='#f4dfb7', anchor='rm')
        if text:
            fn, lines = self.caption(text)
            center = round(w * (.464 if v else .5))
            top = round(h * (.735 if v else .856) - (len(lines) - 1) * fn.size * .64)
            for j, line in enumerate(lines):
                y = top + round(j * fn.size * 1.25)
                d.text((center, y + p(3)), line, font=fn, fill='#080e14', anchor='mm',
                       stroke_width=p(4), stroke_fill=(4, 8, 12, 155))
                d.text((center, y), line, font=fn, fill='#fcf9f1', anchor='mm',
                       stroke_width=p(3 if self.zh else 2), stroke_fill=(4, 8, 12, 236))
        return im

    def plate(self, shot):
        p, v, w, h = self.px, self.vertical, self.w, self.h
        im = Image.new('RGBA', (w, h))
        d = ImageDraw.Draw(im)
        fn, lines = self.title(shot['title'])
        center = round(h * (.417 if v else .465))
        leading = round(fn.size * 1.19)
        y = center - (len(lines) - 1) * leading // 2
        left = round(w * (.073 if v else .062))
        if self.zh:
            x, anchor = round(w * (.464 if v else .5)), 'mm'
            for i, line in enumerate(lines):
                pos = y + leading * i
                d.text((x, pos + p(5)), line, font=fn, fill='#781b20', anchor=anchor,
                       stroke_width=p(10), stroke_fill=(84, 3, 9, 190))
                d.text((x, pos), line, font=fn, fill='#fff6eb', anchor=anchor,
                       stroke_width=p(4), stroke_fill='#79131c')
        else:
            x, anchor = left, 'lm'
            for col in range(w):
                opacity = round(194 * max(0, 1 - col / w * (.74 if v else .96))**1.13)
                d.line((col, 0, col, h), fill=(5, 14, 22, opacity))
            for i, line in enumerate(lines):
                d.text((x, y + leading * i), line, font=fn, fill='#fff5e4', anchor=anchor,
                       stroke_width=p(1), stroke_fill=(0, 0, 0, 120))
            bottom = center + len(lines) * leading // 2 + p(18)
            d.line((x, bottom, x + p(166), bottom), fill='#dfbc79', width=p(2))
            r, cx = p(5), x + p(182)
            d.polygon([(cx-r, bottom), (cx, bottom+r), (cx+r, bottom), (cx, bottom-r)], fill='#dfbc79')
        if 'kicker' in shot:
            f, extra = self.kicker(shot['kicker'])
            base = center - len(lines) * leading // 2 - p(25)
            for i, line in enumerate(reversed(extra)):
                d.text((x, base - round(i * f.size * 1.25)), line, font=f, fill='#f4ce8a',
                       stroke_width=p(1), stroke_fill=(0, 0, 0, 170), anchor=anchor)
        return im
