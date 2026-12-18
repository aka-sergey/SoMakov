"""Frame-accurate Visual Lab timeline preflight and optional UTF-8 caption sidecar."""
import argparse, json, sys
from fractions import Fraction
from pathlib import Path


def timeline(d):
    fps=d['fps']
    if type(fps)!=int or not 1<=fps<=120 or d['format'] not in ['9:16','16:9','1:1']:
        raise ValueError('bad format or fps')
    if not isinstance(d['shots'],list):
        raise ValueError('shots must be an array')
    ids=set()
    t=Fraction()
    out=[]
    for s in d['shots']:
        key=s['id']
        if not isinstance(key,str) or not key.strip() or key in ids or not isinstance(s['visual'],str) or not s['visual'].strip():
            raise ValueError('invalid shot id or visual')
        ids.add(key)
        length=Fraction(str(s['seconds']))
        if length*fps<1:
            raise ValueError('shot shorter than one frame')
        start=round(t*fps)
        t+=length
        end=round(t*fps)
        if end<=start:
            raise ValueError('empty shot')
        cp=s.get('camera_plan',{})
        if 'interval_frames' in cp and cp['interval_frames']!=[start,end]:
            raise ValueError('stale camera interval for '+key)
        if 'event_frame' in cp and not start<=cp['event_frame']<end:
            raise ValueError('event outside shot '+key)
        sec=(end-start)/fps
        warnings=[]
        voice,text=s.get('voice',''),s.get('text','')
        if not isinstance(voice,str) or not isinstance(text,str):
            raise ValueError('voice and text must be strings')
        if len(voice.split())>sec*2.6:
            warnings.append('time the voice')
        if len(text)>sec*17:
            warnings.append('check reading speed')
        if len(text.splitlines())>2 or any(len(line)>42 for line in text.splitlines()):
            warnings.append('review caption wrapping')
        out.append(dict(id=key,first=start,endExclusive=end,warnings=warnings))
    if not ids or t!=Fraction(str(d['seconds'])):
        raise ValueError('total mismatch')
    return out


def srt(plan,rows,field='text'):
    def stamp(frame):
        ms=round(Fraction(frame*1000,plan['fps']))
        h,ms=divmod(ms,3600000)
        m,ms=divmod(ms,60000)
        s,ms=divmod(ms,1000)
        return f'{h:02}:{m:02}:{s:02},{ms:03}'
    entries=[]
    for shot,row in zip(plan['shots'],rows):
        # Remove blank lines so a caption cannot introduce another cue.
        text='\n'.join(x.strip() for x in shot.get(field,'').splitlines() if x.strip())
        if text:
            entries.append(f"{len(entries)+1}\n{stamp(row['first'])} --> {stamp(row['endExclusive'])}\n{text}\n")
    if not entries:
        raise ValueError('no '+field+' captions')
    return '\n'.join(entries)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('--srt',type=Path)
    parser.add_argument('--field',choices=['text','voice'],default='text')
    parser.add_argument('--plan',type=Path)
    a=parser.parse_args()
    state=json.loads(a.source.read_text(encoding='utf-8'))
    if 'state' in state and state['state'] not in ('preview','final','plan'):
        raise ValueError('unresolved Director brief')
    plan=state.get('timeline',state)
    rows=timeline(plan)
    if state.get('frame_count') and state['frame_count']!=rows[-1]['endExclusive']:
        raise ValueError('Director frame count mismatch')
    if a.plan and a.plan.resolve().parent!=a.source.resolve().parent:
        raise ValueError('keep plan beside source to preserve relative assets')
    files=[]
    if a.plan:
        files.append((a.plan,json.dumps(plan,ensure_ascii=False,allow_nan=False,indent=2)+'\n'))
    if a.srt:
        files.append((a.srt,srt(plan,rows,a.field)))
    if len({p.resolve() for p,_ in files})!=len(files) or any(p.exists() or p.is_symlink() for p,_ in files):
        raise ValueError('choose distinct fresh output paths')
    for p,data in files:
        with p.open('x',encoding='utf-8') as f:
            f.write(data)
    print(json.dumps(rows,ensure_ascii=False))


if __name__=='__main__':
    try:main()
    except (ValueError,TypeError,KeyError,OSError,ZeroDivisionError,AttributeError,OverflowError) as e:
        sys.exit(str(e))
