#!/usr/bin/env python3
"""Render local case documentary rushes. No network, model calls or paid operations."""
import argparse, json, math, os, shutil, subprocess, tempfile
from fractions import Fraction
from pathlib import Path
from PIL import Image
from layout import Layout, language
FPS=30
def run(*args):
    subprocess.run([str(a) for a in args],check=True)
def probe(p):
    data=subprocess.check_output(['ffprobe','-v','error','-protocol_whitelist','file,pipe','-show_entries',
        'stream=codec_type,duration,duration_ts,time_base,width,height:format=duration','-of','json',str(p)])
    return json.loads(data)
def duration(info,t):
    s=next((s for s in info['streams'] if s['codec_type']==t),None)
    if not s:raise ValueError(f'Missing {t} track')
    # Avoid a spurious extra frame when ffprobe rounds a repeating decimal upward.
    if isinstance(s.get('duration_ts'),int) and s.get('time_base'):
        return float(s['duration_ts'] * Fraction(s['time_base']))
    return float(s.get('duration') or info.get('format',{}).get('duration',0))
def clock(t):
    secs,millis=divmod(round(t*1000),1000);mins,secs=divmod(secs,60);hrs,mins=divmod(mins,60)
    return f'{hrs:02}:{mins:02}:{secs:02},{millis:03}'
def positive(n):
    if isinstance(n,bool) or not isinstance(n,(int,float)) or not math.isfinite(n) or n<0:raise ValueError(f'Invalid value {n}')
    return n
VIDEO=('.mp4','.mov','.webm','.mkv','.m4v')

def framing(shot,sw,sh,W,H):
    fit=shot.get('fit','contain' if (sw>sh)!=(W>H) else 'cover')
    if fit not in ('cover','crop','contain'):
        raise ValueError('Use fit cover, crop or contain.')
    ax,ay=shot.get('focus',[.5,.5])
    if positive(ax)>1 or positive(ay)>1:raise ValueError('Invalid focus')
    return fit,ax,ay

def media_filter(shot,dims,W,H,n,video):
    fit,ax,ay=framing(shot,*dims,W,H)
    start=f'fps={FPS},tpad=stop_mode=clone:stop=1,' if video else ''
    if fit=='contain':
        hold='' if video else f',fps={FPS},tpad=stop_mode=clone:stop={n}'
        return (f'{start}setsar=1,split=2[fill][frame];'
                f'[fill]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},'
                f'gblur=sigma={min(W,H)/28:.2f},eq=brightness=-0.19:saturation=0.7[soft];'
                f'[frame]scale={W}:{H}:force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1[sharp];'
                f'[soft][sharp]overlay=(W-w)/2:(H-h)/2,setsar=1{hold}')
    z0,z1=shot.get('zoom',[1,1.06]) if not video else [1,1]
    moving=(z0,z1)!=(1,1)
    factor=1 if not moving else (3 if max(W,H)<=1280 else 2)
    w,h=W*factor,H*factor
    scale=(f'scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,'
           f"crop={w}:{h}:x='clip(iw*{ax}-ow/2,0,iw-ow)':y='clip(ih*{ay}-oh/2,0,ih-oh)',setsar=1")
    if video:return start+scale
    if not moving:return scale+f',fps={FPS},tpad=stop_mode=clone:stop={n}'
    return (scale+',format=yuv444p,'
            f"zoompan=z='{z0}+({z1}-{z0})*on/{max(n-1,1)}':x='(iw-iw/zoom)*{ax}':y='(ih-ih/zoom)*{ay}':d={n}:s={W}x{H}:fps={FPS}")

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('plan',type=Path);ap.add_argument('--out',required=True,type=Path)
    ap.add_argument('--font',default=os.getenv('CASE_FONT'));ap.add_argument('--check',action='store_true')
    a=ap.parse_args()
    plan=json.loads(a.plan.read_text(encoding='utf-8-sig'));base=a.plan.resolve().parent
    def file(p):
        f=(base/p).resolve()
        if not f.is_file() or not f.is_relative_to(base):raise ValueError('Missing or external asset '+str(p))
        return f
    for cmd in ['ffmpeg','ffprobe']:
        if not shutil.which(cmd):raise SystemExit('Missing '+cmd)
    clips=plan['shots'];cues=plan['captions']
    lang=language(plan.get('lang'),(item[2] for item in cues))
    layout=Layout(lang,plan.get('aspect','16:9'),plan.get('width'),a.font,plan.get('storyboard',False))
    W,H=layout.w,layout.h
    sound=file(plan['voice']);voice_s=duration(probe(sound),'audio')
    nframes=math.ceil((voice_s+positive(plan.get('tail',.72)))*FPS-1e-9)
    length=nframes/FPS
    if 'max_seconds' in plan and length>positive(plan['max_seconds']):
        raise ValueError('Over runtime cap. Revise the script, record again and keep the ending intact.')
    dims=[]
    if not clips or not cues or clips[0]['at']!=0:raise ValueError('Start at time zero. Include shots and captions.')
    frames=[round(positive(c['at'])*FPS) for c in clips]+[nframes]
    last=0;srt=[]
    for j,(start,end,line) in enumerate(cues,1):
        if not (last<=positive(start)<positive(end)<=length) or round(start*FPS)>=round(end*FPS):raise ValueError('Invalid caption time '+str(j))
        layout.caption(line);last=end
        srt.append(f'{j}\n{clock(start)} --> {clock(end)}\n{line}\n\n')
    for i,c in enumerate(clips):
        p=file(c['src']);n=frames[i+1]-frames[i]
        if n<1:raise ValueError(f'Check shot ordering or end time {i+1}')
        if 'note' in c:layout.note(c['note'])
        if 'kicker' in c:layout.kicker(c['kicker'])
        if 'title' in c:
            layout.title(c['title'])
            if positive(c.get('title_delay',.32))+.52>=n/FPS:raise ValueError('Insufficient title time')
        if p.suffix.lower() in VIDEO:
            info=probe(p);stream=next((s for s in info['streams'] if s['codec_type']=='video'),None)
            if duration(info,'video')+0.0001<positive(c.get('in',0))+n/FPS:raise ValueError(f'Short source at shot {i+1}. Need {n/FPS:.3f}s')
            dims.append((stream['width'],stream['height']))
        else:
            with Image.open(p) as pic:
                dims.append(pic.size);pic.verify()
            z0,z1=c.get('zoom',[1,1.06])
            if not(1<=positive(z0)<=2 and 1<=positive(z1)<=2):raise ValueError('Invalid still zoom')
        framing(c,*dims[-1],W,H)
    if plan.get('bed'):
        duration(probe(file(plan['bed'])),'audio')
        if positive(plan.get('bed_gain',.18))>3:raise ValueError('Bed gain out of range')
    for fx in plan.get('effects',[]):
        if not positive(fx['at'])<length or positive(fx.get('gain',1))>3:raise ValueError('Check effect offsets and gains')
        duration(probe(file(fx['src'])),'audio')
    print(f'{len(clips)} shots / {len(cues)} captions / {W}x{H} @ {FPS} / {length:.3f}s',flush=True)
    if a.check:return
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    def ff(*args):run('ffmpeg','-hide_banner','-v','error','-nostdin','-n',*args)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        tmp=Path(tmp);sequence=[]
        for i,c in enumerate(clips):
            media=file(c['src']);n=frames[i+1]-frames[i];ts=frames[i]
            target=tmp/f'v{i:03d}.mp4';sequence.append(f"file '{target.name}'\nduration {n/FPS:.9f}\n")
            video=media.suffix.lower() in VIDEO
            inp=(['-ss',c.get('in',0)] if video else [])+['-protocol_whitelist','file,pipe','-i',media]
            chain=media_filter(c,dims[i],W,H,n,video)
            layers=[];ce=frames[i+1]
            for l,r,txt in cues:
                f1=max(ts,round(l*FPS));f2=min(ce,round(r*FPS))
                if f1>=f2:continue
                layers.append((f1-ts,f2-ts,txt))
            if not layers:layers=[(0,n,'')]
            if layers[0][0]>0:layers.insert(0,(0,layers[0][0],''))
            if layers[-1][1]<n:layers.append((layers[-1][1],n,''))
            fade=min(.45 if layout.zh else .9, n/FPS,plan.get('tail',.72)) if i==len(clips)-1 else 0
            if fade>0:chain+=f',fade=out:st={n/FPS-fade}:d={fade}'
            filters=[f'[0:v]{chain},format=yuv420p[bg]'];prior='bg'
            def over(png,cond,fade=''):
                nonlocal prior
                idx=(len(filters)+1)//2
                inp.extend(['-protocol_whitelist','file,pipe','-i',png])
                filters.append(f'[{idx}:v]format=rgba{fade}[layer{idx}]')
                filters.append(f"[{prior}][layer{idx}]overlay=0:0:enable='{cond}':format=auto[b{idx}]")
                prior=f'b{idx}'
            if 'title' in c:
                plate=layout.plate(c)
                png=tmp/f'title{i}.png';plate.save(png)
                start=positive(c.get('title_delay',.32))
                over(png,'1',f',loop=loop=-1:size=1:start=0,settb=1/{FPS},setpts=N,fade=t=in:st={start}:d=0.27:alpha=1,fade=t=out:st={n/FPS-.25}:d=0.24:alpha=1')
            # Keep the AI label visible across any gaps between subtitles.
            cursor=0
            for k,(l,r,txt) in enumerate(layers):
                if l>cursor:
                    pic=tmp/f'{i}-{k}gap.png';layout.overlay(c,'').save(pic);over(pic,f'between(n,{cursor},{l-1})')
                pic=tmp/f'{i}-{k}.png';layout.overlay(c,txt).save(pic);over(pic,f'between(n,{l},{r-1})');cursor=r
            filters.append(f'[{prior}]format=yuv420p[result]')
            ff(*inp,'-filter_complex',';'.join(filters),'-map','[result]','-an','-frames:v',n,'-c:v','libx264','-threads','4','-preset','veryfast','-crf','16','-pix_fmt','yuv420p',target)
            if abs(duration(probe(target),'video')-n/FPS)>.02:raise ValueError('Frame count mismatch for shot '+str(i))
        listing=tmp/'list.txt';listing.write_text(''.join(sequence))
        inp=['-f','concat','-safe','1','-i',listing,'-protocol_whitelist','file,pipe','-i',sound]
        filters=[f'[1:a]aresample=48000,apad,atrim=duration={length},aformat=channel_layouts=stereo[voc]']
        channels=['[voc]'];k=2
        if plan.get('bed'):
            gain=positive(plan.get('bed_gain',.18))
            inp+=['-protocol_whitelist','file,pipe','-i',file(plan['bed'])]
            filters.append(f'[{k}:a]aresample=48000,volume={gain},afade=t=out:st={max(0,length-1.4)}:d=1.4[bed]')
            channels.append('[bed]');k+=1
        for fx in plan.get('effects',[]):
            inp+=['-protocol_whitelist','file,pipe','-i',file(fx['src'])]
            filters.append(f"[{k}:a]aresample=48000,volume={fx.get('gain',1)},adelay={round(1000*fx['at'])}:all=1[fx{k}]")
            channels.append(f'[fx{k}]');k+=1
        filters.append(''.join(channels)+f'amix=inputs={len(channels)}:duration=first:normalize=0,loudnorm=I=-16:TP=-1.8:LRA=8,aresample=48000,apad,atrim=duration={length}[mix]')
        ff(*inp,'-filter_complex',';'.join(filters),'-map','0:v','-map','[mix]','-c:v','copy','-c:a','aac','-b:a','192k','-movie_timescale','48000','-movflags','+faststart',out/'film.mp4')
        stat=probe(out/'film.mp4')
        rendered=next(s for s in stat['streams'] if s['codec_type']=='video')
        if (rendered['width'],rendered['height'])!=(W,H):raise ValueError('Master dimensions mismatch')
        if 'max_seconds' in plan and float(stat['format']['duration'])>plan['max_seconds']+1e-6:
            raise ValueError('Container exceeds runtime cap.')
        for k in ('video','audio'):
            if abs(duration(stat,k)-length)>.08:raise ValueError('Master length mismatch '+k)
        run('ffmpeg','-v','error','-xerror','-i',out/'film.mp4','-f','null','-')
        (out/'captions.srt').write_text(''.join(srt),encoding='utf8')
        (out/'verify.json').write_text(json.dumps(stat,indent=2))
        print(out/'film.mp4')
if __name__=='__main__':
    try:main()
    except (KeyError, IndexError, TypeError, ValueError, OSError, subprocess.CalledProcessError) as e:
        raise SystemExit(f'Render stopped · {e}')
