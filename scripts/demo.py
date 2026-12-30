#!/usr/bin/env python3
"""Generate original faceless fictional proof scenes and render without any provider."""
import argparse
import json
import math
import os
import random
import shutil
import subprocess
import sys
from pathlib import Path
import wave
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from layout import face_for

W,H=720,1280
PALETTE={"paper":"#d9caaa","ink":"#09141b","accent":"#e1b273","muted":"#354d52"}
EN=(
    ("THE MISSING PAGE", "One page was missing from a file.", "The archive corridor"),
    ("THE EMPTY SLOT", "But there was no sign of forced entry.", "One missing page"),
    ("CHECK THE LOG", "The return log listed the page separately.", "Return record"),
    ("RESOLVED", "It was filed under the wrong date.", "The page returns"))
ZH=(
    ("消失的一页", "档案里少了一页。", "档案馆"),
    ("缺失的位置", "现场并无异常进入的迹象。", "缺少一页"),
    ("核对登记", "归还记录写明了单独存档。", "归还记录"),
    ("谜底揭晓", "原来是日期归档有误。", "档案归位"))

def canvas(point):
    im=Image.new("RGB",(W,H))
    px,py=point
    # Soft light falloff in an archival teal / amber palette.
    raw=[]
    for y in range(H):
        for x in range(W):
            spread=math.exp(-((x-px)**2/(230**2)+(y-py)**2/(350**2))/2)
            raw.append((int(8+spread*32+y/H*6),int(19+spread*38),int(25+spread*33)))
    im.putdata(raw)
    return im

def fill_polygon(d, points, color, border=None, width=2):
    d.polygon(points,fill=color)
    if border: d.line(points+[points[0]],fill=border,width=width,joint="curve")

def mannequin(d,x,y,s=1,side=False):
    # Original anonymous stylized mannequin; no real person's likeness.
    z=lambda a:int(a*s)
    d.ellipse((x-z(104),y+z(282),x+z(104),y+z(311)),fill="#080f15")
    d.polygon([(x-z(72),y+z(114)),(x-z(43),y+z(282)),(x-z(7),y+z(282)),(x+z(5),y+z(172)),(x+z(34),y+z(282)),(x+z(71),y+z(282)),(x+z(77),y+z(112))],fill="#1a2c36")
    d.rounded_rectangle((x-z(59),y-z(10),x+z(59),y+z(133)),radius=z(26),fill="#38535b",outline="#57747a",width=z(2))
    fill_polygon(d,[(x-z(58),y+z(7)),(x-z(91),y+z(42)),(x-z(82),y+z(112)),(x-z(46),y+z(103))],"#314751")
    fill_polygon(d,[(x+z(57),y+z(5)),(x+z(91),y+z(39)),(x+z(84),y+z(112)),(x+z(48),y+z(103))],"#314751")
    d.ellipse((x-z(38),y-z(97),x+z(38),y-z(8)),fill="#d8ddd7")
    d.ellipse((x-z(35),y-z(94),x+z(23),y-z(14)),fill="#e9e7da")
    d.polygon([(x-z(35),y-z(7)),(x+z(35),y-z(7)),(x+z(13),y+z(35)),(x-z(11),y+z(35))],fill="#1e323c")

def shelf(d,x,y,width,height,angle=0):
    d.rectangle((x,y,x+width,y+height),fill="#162a2e",outline="#395653",width=3)
    for k in range(5):
        cy=y+(k+1)*height//5
        d.rectangle((x,cy-8,x+width,cy),fill="#7c6950")
        for i in range(9):
            w=max(7,width//12)
            xx=x+9+i*(width-15)//9
            h=35+(i*17+k*23)%46
            d.rectangle((xx,cy-9-h,xx+w,cy-9),fill=["#baa782","#4b6769","#85795b"][i%3])

def shot(i,lang):
    im=canvas([(360,500),(515,430),(365,440),(335,495)][i]);d=ImageDraw.Draw(im)
    gold="#e2b575"
    if i==0:
        # Vanishing lines and shelves: establish the setting, not factual footage.
        d.polygon([(0,0),(170,385),(170,930),(0,H)],fill="#0a171f")
        d.polygon([(W,0),(550,385),(550,930),(W,H)],fill="#0a171f")
        d.polygon([(0,H),(170,930),(550,930),(W,H)],fill="#213238")
        for n in range(8):
            y=930+n*43;d.line((0,y,W,y),fill="#495353",width=1)
        for x in (0,112,218,360,502,608,719):d.line((360,690,x,H),fill="#465759",width=2)
        d.rectangle((182,393,540,925),outline="#69807a",width=4)
        d.rectangle((315,400,405,425),fill=gold)
        shelf(d,28,460,130,430);shelf(d,562,460,130,430)
        mannequin(d,361,650,1.27)
    elif i==1:
        d.rounded_rectangle((75,300,646,860),radius=15,fill="#172a31",outline="#7a8276",width=4)
        for y in (480,645,820):d.rectangle((89,y,632,y+7),fill="#d2b87f")
        for k in range(3):
            for n in range(7):
                x=104+n*71;y=465+k*165
                if (k,n)==(1,3):
                    d.rounded_rectangle((x-4,y-122,x+46,y),radius=4,outline=gold,width=5)
                    d.line((x+21,y-103,x+21,y-18),fill=gold,width=2)
                    continue
                d.rounded_rectangle((x,y-98-(n*13+k*7)%35,x+47,y),radius=4,fill=["#958d68","#436169","#b4a079"][n%3],outline="#182d35",width=3)
                d.line((x+14,y-24,x+37,y-24),fill="#ddd2ad",width=2)
        d.line((359,578,422,505),fill=gold,width=3)
        d.ellipse((418,499,432,513),fill=gold)
    elif i==2:
        # Oversized source-led schematic, no invented real document.
        d.polygon([(86,882),(640,882),(684,960),(44,960)],fill="#273b40")
        d.rounded_rectangle((104,333,614,823),radius=16,fill="#20353a",outline="#81908b",width=4)
        d.rounded_rectangle((138,382,579,787),radius=12,fill="#d9caab",outline="#aa9874",width=4)
        d.line((360,397,360,775),fill="#9c8c6a",width=3)
        for k in range(7):
            yy=444+k*44
            d.line((175,yy,337,yy),fill="#7f826c",width=2)
            d.line((380,yy,545,yy),fill="#7f826c",width=2)
            if k==4:d.rounded_rectangle((373,yy-15,551,yy+15),radius=5,fill="#bd8856",outline="#694934")
        d.ellipse((455,609,544,698),outline="#8d593f",width=6)
        d.line((515,685,583,755),fill="#8d593f",width=9)
    else:
        d.rectangle((120,390,603,889),fill="#172a31",outline="#81908b",width=4)
        for yy in (540,700,870):d.line((136,yy,587,yy),fill="#b49b77",width=6)
        mannequin(d,250,580,1.22)
        d.rounded_rectangle((358,560,506,733),radius=9,fill="#c9bb98",outline="#816340",width=4)
        for yy in (590,623,656,690): d.line((380,yy,480,yy),fill="#756b4e",width=3)
        d.line((393,668,418,689,471,623),fill="#32756b",width=9,joint="curve")
        d.polygon([(334,690),(358,646),(348,711)],fill="#d3d9d0")
    # Soft vignette + deterministic paper grain, independent of third-party media.
    rng=random.Random(113+i)
    noise=Image.new("L",(W,H));noise.putdata([rng.randrange(30,226) for _ in range(W*H)])
    noise=noise.convert("RGB")
    im=Image.blend(im,noise,.035)
    vignette=Image.new("L",(W,H),0);vd=ImageDraw.Draw(vignette)
    vd.ellipse((-100,-60,W+100,H+60),fill=255);vignette=vignette.filter(ImageFilter.GaussianBlur(91))
    im=Image.composite(im,Image.new("RGB",(W,H),"#061017"),vignette)
    d=ImageDraw.Draw(im)
    font_path,font_index=face_for(lang)
    small=ImageFont.truetype(font_path,24,index=font_index)
    tiny=ImageFont.truetype(font_path,18,index=font_index)
    story=(ZH if lang=="zh" else EN)[i]
    d.text((50,168),"虚构示例 / FICTIONAL" if lang=="zh" else "FICTIONAL DEMO",font=small,fill="#e5bd82")
    d.line((50,206,670,206),fill="#6b786e",width=2)
    d.text((50,233),f"0{i+1}  /  {story[2]}",font=small,fill="#dae0d6")
    d.line((50,1135,670,1135),fill="#6b786e",width=2)
    d.text((50,1155),"本地原创图形 · 无视频 API" if lang=="zh" else "LOCAL ILLUSTRATION · NO VIDEO API",font=tiny,fill="#c6cdbf")
    return im

def silent(path, seconds):
    with wave.open(str(path),"wb") as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(24000);f.writeframes(b"\x00\x00"*int(24000*seconds))

def local_flite(out, story):
    # English-only installed FFmpeg Flite, static original text. Never downloads voices or media.
    # Convert each take to mono 24kHz PCM, read samples, and preserve measured cue timing.
    shots=[]; captions=[]; audio=bytearray(); frame_rate=24000
    ff=["ffmpeg","-hide_banner","-v","error","-nostdin","-n"]
    for i,row in enumerate(story):
        text=row[1]
        if not text.isascii() or not all(c.isalnum() or c in " .," for c in text):
            raise ValueError("Static English demo text contains unexpected characters.")
        take=out/f"take-{i+1}.wav"
        subprocess.run(ff+["-f","lavfi","-i",f"flite=text='{text}':voice=slt","-ac","1","-ar","24000","-c:a","pcm_s16le",str(take)],check=True)
        with wave.open(str(take),"rb") as f:
            if f.getframerate()!=frame_rate or f.getnchannels()!=1 or f.getsampwidth()!=2: raise ValueError("Voice format mismatch.")
            frames=f.getnframes(); raw=f.readframes(frames)
        start=len(audio)/(frame_rate*2)
        shots.append(start)
        lead=int(.30*frame_rate)
        audio.extend(b"\x00\x00"*lead);audio.extend(raw)
        sec=frames/frame_rate
        captions.append([start+.30,start+.30+sec,text])
        slot=max(4,math.ceil(sec+.65))
        audio.extend(b"\x00\x00"*(slot*frame_rate-frames-lead))
    path=out/"voice.wav"
    with wave.open(str(path),"wb") as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(frame_rate);f.writeframes(audio)
    return path.name,shots,captions,len(audio)/(frame_rate*2)

def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument("--lang",choices=("en","zh"),default="en")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--aspect",choices=("9:16","16:9"),default="9:16")
    p.add_argument("--narration",choices=("silent","local-flite"),default="silent")
    a=p.parse_args()
    if a.narration=="local-flite" and a.lang!="en": raise SystemExit("Local Flite demo is English-only; use authorized Mandarin narration separately.")
    for bin in ("ffmpeg","ffprobe"):
        if not shutil.which(bin): raise SystemExit("Requires FFmpeg and ffprobe already installed.")
    os.umask(0o077)
    out=a.out.resolve();out.mkdir(mode=0o700,parents=True,exist_ok=False)
    story=ZH if a.lang=="zh" else EN
    for i in range(4):
        shot(i,a.lang).save(out/f"scene-{i+1}.png")
    if a.narration=="local-flite":
        voice,starts,cues,voice_seconds=local_flite(out,story)
    else:
        silent(out/"silent.wav",16);voice="silent.wav";starts=[i*4 for i in range(4)];cues=[[i*4+.4,i*4+3.8,row[1]] for i,row in enumerate(story)];voice_seconds=16
    width=720 if a.aspect=="9:16" else 1280
    plan={"lang":a.lang,"aspect":a.aspect,"width":width,"max_seconds":math.ceil(voice_seconds+1),"voice":voice,"tail":1,
          "shots":[{"at":starts[i],"src":f"scene-{i+1}.png","zoom":[1,1.025],"focus":[.5,.5],"fit":"cover" if a.aspect=="9:16" else "contain",
                    "note":"虚构故事" if a.lang=="zh" else "FICTIONAL",**({"title":story[i][0],"kicker":"原创虚构示例" if a.lang=="zh" else "FICTIONAL DEMO"} if i==0 else {})} for i in range(4)],
          "captions":cues}
    plan_path=out/"plan.json";plan_path.write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding="utf-8")
    script=Path(__file__).resolve().with_name("render.py")
    subprocess.run([sys.executable,"-B",str(script),str(plan_path),"--out",str(out/"cut"),"--check"],check=True)
    subprocess.run([sys.executable,"-B",str(script),str(plan_path),"--out",str(out/"cut")],check=True)
    proof={"fictional":True,"media_origin":"original procedural illustration","additional_video_api_spend_usd":"0",
           "new_model_requests":0,"audio":"silent caption-only" if a.narration=="silent" else "English local Flite speech","rendered":True,"width":width,"height":1280 if a.aspect=="9:16" else 720,
           "duration_seconds":voice_seconds+1,"fps":30}
    (out/"demo-proof.json").write_text(json.dumps(proof,indent=2),encoding="utf-8")
    print(out/"cut"/"film.mp4")
if __name__=="__main__": main()
