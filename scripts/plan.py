"""Source seconds in, integer output frames out. No network dependencies."""
import json
import re
import math
from pathlib import Path

FPS = 30


def save(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


def stamp(f):
    ms = round(f * 1000 / FPS)
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'


def srt(events):
    return '\n'.join(f"{i}\n{stamp(a['start'])} --> {stamp(a['end'])}\n{a['text']}\n"
                     for i, a in enumerate(events, 1))


def read_srt(path):
    def parse(s):
        h, m, sec, ms = map(int, re.split('[:,.]', s))
        return round(((h*60+m)*60+sec+ms/1000)*FPS)
    result = []
    for block in re.split(r'\n\s*\n', Path(path).read_text(encoding='utf-8-sig').strip()):
        lines = block.splitlines()
        if lines and lines[0].strip().isdigit():
            lines.pop(0)
        if len(lines) < 2 or '-->' not in lines[0]:
            raise ValueError('SRT 格式有误，检查时间行和空行')
        a, b = map(parse, lines[0].split('-->'))
        result.append(dict(start=a, end=b, text=' '.join(lines[1:]).strip()))
    return result


def transcribe(wav, model, terms):
    import wave
    import numpy as np
    from faster_whisper import WhisperModel
    with wave.open(str(wav), 'rb') as src:
        pcm = np.frombuffer(src.readframes(src.getnframes()), dtype='<i2').astype('float32') / 32768
    engine = WhisperModel(model, device='cpu', compute_type='int8')
    segments, _ = engine.transcribe(pcm, language='zh', word_timestamps=True, beam_size=4,
        condition_on_previous_text=False, initial_prompt=terms or None)
    cues = []
    for seg in segments:
        words = seg.words or []
        start, text = None, ''
        for i, word in enumerate(words):
            if start is None:
                start = word.start
            text += word.word
            if (i == len(words)-1 or len(text) >= 14 or
                    re.search('[，。！？,!?]$', text) or words[i+1].start-word.end > .55):
                begin = max(round(start*FPS), cues[-1]['end'] if cues else 0)
                end = round(word.end*FPS)
                if end > begin and text.strip('，, '):
                    cues.append(dict(start=begin, end=end, text=text.strip('，, ')))
                start, text = None, ''
    return cues


def validate(cues, frames):
    prev = 0
    if not cues:
        raise ValueError('没有可用字幕，请提供带时间码的原片 SRT')
    for c in cues:
        if not prev <= c['start'] < c['end'] <= frames+1 or not c['text'].strip():
            raise ValueError(f'字幕重叠、空白或超出原片长度 {c}')
        c['end'] = min(c['end'], frames)
        if c['start'] >= c['end']:
            raise ValueError('末尾字幕越界')
        prev = c['end']


def propose(cues, silence, frames, dedup):
    cuts, review = [], []
    for a, b in silence:
        if b-a < 23:
            continue
        # Protect speech even if a soft voice was classified as silence.
        for c in cues:
            if c['start'] >= b:
                break
            if c['end'] <= a:
                continue
            if c['start']-a >= 23:
                cuts.append([a+6, c['start']-6])
            a = max(a, c['end'])
        if b-a >= 23:
            cuts.append([a+6 if a else 0, b-6 if b<frames else frames])
    for a,b in zip(cues, cues[1:]):
        left,right = (re.sub(r'[^\w]', '', c['text']) for c in (a,b))
        if len(left)>=4 and right.startswith(left) and b['start']-a['end']<36:
            review.append([a['start'], a['end'], a['text']])
            if dedup and left==right:
                cuts.append([a['start'], b['start']])
    return cuts,review


def keep_ranges(frames, cuts):
    result, head = [], 0
    for a,b in sorted(cuts):
        if not 0 <= a < b <= frames:
            raise ValueError('删除区间越界')
        if a > head:
            result.append([head,a])
        head = max(head,b)
    if head < frames:
        result.append([head,frames])
    if not result:
        raise ValueError('没有保留画面')
    return result


def map_frame(f, ranges):
    return sum(max(0,min(b,f)-a) for a,b in ranges)


def layout(cues, ranges, theme, assets):
    events,chapters,used = [],[],set()
    for c in cues:
        a,b = [map_frame(c[k],ranges) for k in ('start','end')]
        if b <= a:
            continue
        text=c['text']
        kind = c.get('type','auto')
        if kind=='auto':
            if re.match(r'^(第[一二三四五六七八九\d]+[点步章、，]|最后一点)',text) and b-a>=39:
                kind='chapter'
            elif text.startswith(('总结一下','记住这句话','一句话总结')):
                kind='note'
            elif any(k in text for k in theme['keywords']):
                kind='focus'
            else:
                kind='speaker'
        if kind not in ('focus','chapter','speaker','note'):
            raise ValueError('未知字幕类别 '+kind)
        row=dict(start=a,end=b,text=text,type=kind)
        if kind=='chapter':
            title=c.get('title') or re.split('[，。！？,]',text)[0][:12] or text[:10]
            chapters.append(dict(start=a,title=title,index=len(chapters)+1))
        elif kind=='speaker':
            chosen=c.get('asset')
            if chosen is None:
                scored=[(max((len(k) for k in re.split(r'[-_ .、]+',Path(name).stem)
                         if len(k)>=2 and k in text), default=0),name)
                         for name in assets if name not in used]
                score,chosen=max(scored,default=(0,''))
                if not score:
                    chosen=''
            if chosen:
                if chosen not in assets:
                    raise ValueError('素材必须来自指定目录 '+chosen)
                row['source']=chosen
                row['image']=Path(chosen).suffix.lower() in ('.png','.jpg','.jpeg','.webp')
                used.add(chosen)
        events.append(row)
    if not events:
        raise ValueError('没有保留字幕')
    return events,chapters
