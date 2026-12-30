#!/usr/bin/env python3
"""Resolve the requested deliverable offline before creating any model menu."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

INTENTS=('new','reframe','reuse','social','upload','resume','quote','rehearsal','preview','topics')
LANGS=('en','zh')
RATIOS=('16:9','9:16')

def probe(target,folder):
    modules=['numpy','scipy','soundfile','onnxruntime','kokoro_onnx']
    if target=='zh':
        modules+=['misaki','ordered_set','pypinyin']
    missing=[key for key in modules if importlib.util.find_spec(key) is None]
    absent=[name for name in ('kokoro-v1.0.onnx','voices-v1.0.bin')
            if not folder or not (folder/name).is_file() or not (folder/name).stat().st_size]
    font=False
    try:
        from layout import face_for
        font=bool(face_for(target,os.getenv('CASE_FONT')))
    except (ImportError,ValueError,OSError):
        pass
    return dict(voice_modules_missing=missing,weights_missing=absent,font=font,
                synthesis_dependencies_found=not (missing or absent))

def doctor():
    """Check the current interpreter only. No installs, downloads, keys or account probes."""
    home=os.getenv('KOKORO_HOME')
    folder=Path(home).expanduser() if home else None
    tools={k:bool(shutil.which(k)) for k in ('ffmpeg','ffprobe')}
    for binary,flag,features in [('ffmpeg','-encoders',['libx264','aac']),('ffmpeg','-filters',['zoompan','overlay','scale','loudnorm'])]:
        if tools[binary]:
            try:
                out=subprocess.check_output([binary,'-hide_banner',flag],stderr=subprocess.STDOUT,timeout=10,text=True)
                tools.update({f:any(len(w)>1 and w[1]==f for w in map(str.split,out.splitlines())) for f in features})
            except (OSError,subprocess.SubprocessError):
                tools[flag]='unknown'
    return dict(python=sys.version.split()[0],pillow=importlib.util.find_spec('PIL') is not None,
                tools=tools,voices={k:probe(k,folder) for k in LANGS},
                note='Check each intended Python environment separately. Missing TTS can use supplied narration.')

def resolve(intent,ui_lang='en',output_lang=None,aspect=None,platform='',title='',ui='native',check_tools=False):
    zh=ui_lang=='zh'
    vertical=platform.lower() in ('tiktok','douyin','reels','shorts','instagram','xiaohongshu','rednote','抖音','小红书')
    questions=[]
    choices={}
    def add(key,q,rows):
        choices[key]=dict(rows)
        questions.append(dict(title=q,options=list(choices[key])))
    if intent in ('new','preview') and not output_lang:
        add('output_lang','这一集用哪种语言配音、写字幕和画面文字？' if zh else 'Which language should the narration, captions and graphics use?',
            [('英文','en'),('中文普通话','zh')] if zh else [('English','en'),('Mandarin Chinese','zh')])
    if intent in ('new','preview','reframe') and not aspect:
        opts=[('16:9 横屏' if zh else '16:9 landscape','16:9'),('9:16 竖屏' if zh else '9:16 portrait','9:16')]
        add('aspect','本集用哪个画幅？' if zh else 'Which frame should we compose for?',opts[::-1] if vertical else opts)
    result=dict(intent=intent,title=title,platform=platform,lang=ui_lang,output_lang=output_lang,aspect=aspect,
                state='awaiting_format' if questions else 'ready',
                questions=questions if ui=='native' else [],bindings=choices,
                text_questions=[q['title']+' '+' / '.join(q['options']) for q in questions],
                plan_defaults={'lang':output_lang,'aspect':aspect} if output_lang and aspect else {},
                ui=ui,spend_approved=False,submitted=0)
    if check_tools:result['environment']=doctor()
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--intent',choices=INTENTS,required=True)
    p.add_argument('--lang',choices=LANGS,default='en')
    p.add_argument('--output-lang',choices=LANGS)
    p.add_argument('--aspect',choices=RATIOS)
    p.add_argument('--title',default='')
    p.add_argument('--platform',default='')
    p.add_argument('--ui',choices=['native','text','headless'],default='native')
    p.add_argument('--doctor',action='store_true')
    a=p.parse_args()
    print(json.dumps(resolve(a.intent,a.lang,a.output_lang,a.aspect,a.platform,a.title,a.ui,a.doctor),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
