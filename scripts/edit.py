"""LaoChen local video editor. All source media stay outside the repository."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import math
from pathlib import Path

from plan import (FPS, keep_ranges, layout, propose, read_srt, save, srt,
                  transcribe, validate)

ROOT=Path(__file__).resolve().parents[1]
SIZES={'9:16':(1080,1920),'3:4':(1080,1440),'16:9':(1920,1080)}
RENDER=ROOT/'remotion'/'render.cjs'


def run(*cmd):
    proc=subprocess.run([str(i) for i in cmd], stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                        encoding='utf8',errors='replace')
    if proc.returncode:
        raise RuntimeError(str(cmd[0])+' failed\n'+(proc.stderr or proc.stdout)[-1800:])
    return proc


def ff(*cmd):
    return run('ffmpeg','-nostdin','-hide_banner','-loglevel','error','-xerror',*cmd)


def probe(file):
    if not file.is_file():
        raise FileNotFoundError(file)
    data=json.loads(run('ffprobe','-v','error','-show_entries',
        'stream=width,height,codec_type,duration:format=duration','-of','json',file).stdout)
    v=next(x for x in data['streams'] if x['codec_type']=='video')
    a=next((x for x in data['streams'] if x['codec_type']=='audio'),None)
    if a is None:
        raise ValueError('输入视频缺少音轨')
    dur=float(data['format']['duration'])
    return v['width'],v['height'],float(v.get('duration',dur)),float(a.get('duration',dur))


def doctor():
    for exe in ['ffmpeg','ffprobe','node']:
        if not shutil.which(exe):
            raise RuntimeError('请先安装 '+exe)
    from importlib.metadata import version
    print('Python', sys.version.split()[0], 'faster-whisper',version('faster-whisper'))
    if 'libx264' not in run('ffmpeg','-hide_banner','-encoders').stdout:
        raise RuntimeError('FFmpeg 需要支持 libx264')
    subprocess.run(['node',str(RENDER),'check'],check=True,cwd=ROOT)


def analyze(args,out):
    src=args.input.resolve()
    w,h,dur,aud=probe(src)
    frames=round(dur*FPS)
    if abs(dur-aud)>.45:
        raise ValueError('原片音画长度差距超过 450 ms，请先检查')
    log=run('ffmpeg','-hide_banner','-nostdin','-xerror','-i',src,'-map','0:v:0',
            '-map','0:a:0','-af','silencedetect=n=-47dB:d=0.7','-f','null','-').stderr
    silence=[]
    for a,b in re.findall(r'silence_start: ([0-9.]+).*?silence_end: ([0-9.]+)',log,re.S):
        silence.append([round(float(a)*FPS),min(frames,round(float(b)*FPS))])
    if args.srt:
        cues=read_srt(args.srt)
    else:
        wav=out/'speech.wav'
        ff('-i',src,'-vn','-ar','16000','-ac','1',wav)
        cues=transcribe(wav,args.model,args.terms)
    validate(cues,frames)
    cuts,review=propose(cues,[] if args.no_trim else silence,frames,args.dedup)
    data=dict(fps=FPS,frames=frames,cuts=cuts,review=review,cues=cues)
    save(out/'edit.json',data)
    (out/'original.srt').write_text(srt(cues),encoding='utf8')
    print('原片时间轴',out/'edit.json','重复候选',len(review),flush=True)
    return data


def master(src,out,ranges):
    graph=[]
    nodes=[]
    for i,(a,b) in enumerate(ranges):
        t=(b-a)/FPS
        fade=min(.012,t/4)
        graph.append(f'[0:v]trim=start={a/FPS}:end={b/FPS},setpts=PTS-STARTPTS,'
            f'fps=30,tpad=stop_mode=clone:stop_duration=0.1,trim=end_frame={b-a},setpts=N/(30*TB)[v{i}]')
        graph.append(f'[0:a]atrim=start={a/FPS}:end={b/FPS},asetpts=PTS-STARTPTS,'
            f'aresample=48000,apad,atrim=end_sample={(b-a)*1600},'
            f'afade=in:d={fade},afade=out:st={t-fade}:d={fade}[a{i}]')
        nodes.append(f'[v{i}][a{i}]')
    graph.append(''.join(nodes)+f'concat=n={len(nodes)}:v=1:a=1[v][a]')
    script=out/'edits.txt'
    script.write_text(';\n'.join(graph),encoding='ascii')
    ff('-i',src,'-filter_complex_script',script,'-map','[v]','-c:v','libx264',
        '-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-an',out/'public'/'master.mp4',
        '-map','[a]','-vn','-c:a','pcm_s24le',out/'voice.wav')


def mix(out,events,sound,frames):
    # Generate short, original, softly decaying cues. No samples or music bundled.
    fx=[]
    if sound:
        last=-100
        for c in events:
            if c['type'] not in ('chapter','focus') or c['start']-last<30:
                continue
            last=c['start']
            freq=659 if c['type']=='chapter' else 988
            fx.append(f'sine=f={freq}:r=48000:d=0.24,volume=-11dB,afade=in:d=0.009,'
                      f'afade=out:st=0.012:d=0.22,adelay={round(last*1000/FPS)}:all=1[s{len(fx)}]')
    graph=['[1:a]highpass=f=65,loudnorm=I=-16:TP=-2:LRA=9,aresample=48000[vox]']+fx
    graph.append('[vox]'+''.join(f'[s{i}]' for i in range(len(fx)))+
                 f'amix=inputs={1+len(fx)}:duration=first:normalize=0,'
                 f'alimiter=limit=0.86:level=0:latency=1,apad,atrim=end_sample={frames*1600}[mix]')
    path=out/'audio.txt'
    path.write_text(';\n'.join(graph),encoding='ascii')
    ff('-i',out/'silent.mp4','-i',out/'voice.wav','-filter_complex_script',path,
       '-map','0:v','-map','[mix]','-c:v','copy','-c:a','aac','-b:a','160k',
       '-movflags','+faststart',out/'final.mp4')


def qa(out,events,w,h,frames):
    file=out/'final.mp4'
    width,height,video,audio=probe(file)
    log=run('ffmpeg','-nostdin','-hide_banner','-xerror','-i',file,'-vf',
        'blackdetect=d=0.4:pix_th=0.05','-af','volumedetect','-f','null','-').stderr
    warnings=[x.strip() for x in log.splitlines() if 'black_start:' in x or 'max_volume:' in x]
    for cue in events:
        if len(cue['text'])>18 or len(cue['text'])*30/(cue['end']-cue['start'])>12:
            warnings.append('长字幕或语速快，需复看 '+str(cue['start']))
    ok=(width,height)==(w,h) and max(abs(audio-video),abs(video-frames/FPS))<.11
    save(out/'qa.json',dict(ok=ok,video=video,audio=audio,width=width,height=height,
                            review=warnings,manual=['口型','专名','字幕遮脸','实际听感']))
    if not ok:
        raise RuntimeError('成片长度或分辨率不符，查看 qa.json')
    print('完成',file,'请查看 qa.json')


def make(args):
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    src=args.input.resolve()
    if args.edit:
        data=json.loads(args.edit.read_text(encoding='utf-8-sig'))
        if data['fps']!=30 or abs(round(probe(src)[2]*30)-data['frames'])>1:
            raise ValueError('剪辑表与原片时长或帧率不符')
        validate(data['cues'],data['frames'])
        save(out/'edit.json',data)
    else:
        data=analyze(args,out)
    if args.plan_only:
        return
    ranges=keep_ranges(data['frames'],data['cuts'])
    frames=sum(b-a for a,b in ranges)
    theme=json.loads((ROOT/'presets'/'laochen.json').read_text(encoding='utf8'))
    if args.theme:
        theme.update(json.loads(args.theme.read_text(encoding='utf-8-sig')))
    if not (.5<=theme['captionY']<=.86 and 1<=theme['zoom']<=2 and
            all(0<=theme[k]<=1 for k in ['focusX','focusY'])):
        raise ValueError('检查 captionY / zoom / focusX / focusY')
    assets={}
    if args.assets:
        assets={p.name:p.resolve() for p in sorted(args.assets.iterdir()) if p.is_file() and
                not p.is_symlink() and p.resolve()!=src and
                p.suffix.lower() in ('.png','.jpg','.jpeg','.webp','.mov','.mp4','.m4v')}
    events,chapters=layout(data['cues'],ranges,theme,assets)
    public=out/'public'
    public.mkdir()
    fonts={}
    for name,path in [('LCSerif',args.serif),('LCSans',args.sans)]:
        if path:
            if path.suffix.lower() not in ('.otf','.ttf','.woff2'):
                raise ValueError('字体需是 TTF、OTF 或 WOFF2')
            fonts[name]=name+path.suffix
            if path.suffix.lower()=='.woff2':
                shutil.copyfile(path,public/fonts[name])
            else:
                from fontTools import subset
                glyphs='0123456789—　'+theme.get('signature','')+''.join(e['text'] for e in events)
                glyphs+=''.join(c['title'] for c in chapters)
                subset.main([str(path),'--text='+''.join(sorted(set(glyphs))),
                             '--output-file='+str(public/fonts[name])])
    for i,e in enumerate(events):
        if 'source' in e:
            file=assets[e['source']]
            if e['image']:
                e['asset']=f'asset{i}'+file.suffix
                shutil.copyfile(file,public/e['asset'])
            else:
                e['asset']=f'asset{i}.mp4'
                ff('-i',file,'-an','-vf','fps=30,tpad=stop_mode=clone:stop_duration=60',
                   '-frames:v',e['end']-e['start'],'-c:v','libx264','-pix_fmt','yuv420p',public/e['asset'])
    w,h=SIZES[args.ratio]
    if args.preview:
        w,h=w//2,h//2
    save(out/'timeline.json',dict(events=events,chapters=chapters,ranges=ranges,fonts=fonts,
                                    theme=theme,width=w,height=h,frames=frames))
    (out/'final.srt').write_text(srt(events),encoding='utf8')
    master(src,out,ranges)
    subprocess.run(['node',str(RENDER),str(out)],cwd=ROOT,check=True)
    mix(out,events,theme['sound'] and not args.quiet,frames)
    qa(out,events,w,h,frames)


def main():
    p=argparse.ArgumentParser(description='老陈口播剪辑助手 1.0')
    p.add_argument('input',nargs='?',type=Path)
    for key in ('out','assets','srt','edit','theme','serif','sans'):
        p.add_argument('--'+key,type=Path)
    for key in ('plan-only','no-trim','dedup','preview','quiet','check'):
        p.add_argument('--'+key,action='store_true')
    p.add_argument('--ratio',choices=SIZES,default='9:16')
    p.add_argument('--model',default='base')
    p.add_argument('--terms',default='')
    args=p.parse_args()
    if args.check:
        doctor()
        return
    if not args.input or not args.out or (args.edit and args.srt):
        p.error('请给出原片和 --out 新目录，--edit 与 --srt 互斥')
    make(args)


if __name__=='__main__':
    main()
