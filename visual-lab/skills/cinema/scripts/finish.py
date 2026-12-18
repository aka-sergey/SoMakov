"""Non-destructive SDR finishing of one assembled local Visual Lab master."""
import argparse, array, json, math, random, subprocess, sys, tempfile, wave
from pathlib import Path

RATE = 48000
def require(test, message):
    if not test:
        raise ValueError(message)

def number(v, lo, hi):
    require(type(v) in (float,int) and math.isfinite(v) and lo <= v <= hi, f'expected {lo}..{hi}')
    return v

def window(item, total, default):
    start = number(item['at'],0,total)
    dur = number(item.get('duration',default),.001,total)
    require(start+dur <= total+1e-8, 'event outside plan')
    return start, dur

def synth(cues, total, path):
    events = []
    rng = random.Random(37)
    for cue in cues:
        kind=cue['kind']
        require(kind in ('click','sweep','chime'),'unknown cue')
        at,dur=window(cue,total,dict(click=.055,sweep=.45,chime=.32)[kind])
        require(dur<=6,'max 6 seconds per cue')
        gain=number(cue.get('gain',.22),0,.8)
        f=number(cue.get('hz',dict(click=1200,sweep=240,chime=660)[kind]),40,4200)
        events.append((round(at*RATE),round(dur*RATE),kind,gain,f))
    events.sort(reverse=True)
    with wave.open(str(path),'wb') as out:
        out.setparams((1,2,RATE,0,'NONE','NONE'))
        size=round(total*RATE)
        active=[]
        for start in range(0,size,8192):
            end=min(size,start+8192)
            while events and events[-1][0]<end:
                active.append(events.pop())
            if not active:
                out.writeframesraw(bytes(2*(end-start)))
                continue
            buf=[0.]*(end-start)
            for onset,length,kind,gain,f in active:
                for n in range(max(start,onset),min(end,onset+length)):
                    u=(n-onset)/length
                    phase=math.tau*f*(n-onset)/RATE
                    if kind=='sweep':
                        v=math.sin(math.pi*u)**2*(.68*math.sin(phase*(.42+.5*u))+.32*rng.uniform(-1,1))
                    else:
                        decay=9 if kind=='click' else 5
                        tail=.08*math.sin(phase*2.013) if kind=='chime' else .23*rng.uniform(-1,1)
                        v=min(u*65,1)*(1-u)*math.exp(-decay*u)*(.75*math.sin(phase)+tail)
                    buf[n-start]+=gain*v
            active=[e for e in active if e[0]+e[1]>end]
            pcm=array.array('h',(round(32000*math.tanh(v)) for v in buf))
            if sys.byteorder=='big':
                pcm.byteswap()
            out.writeframesraw(pcm.tobytes())

def probe(src):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-protocol_whitelist','file',
        '-show_streams','-show_format','-of','json',str(src)]))

def render(plan,src,dest):
    require(src.is_file() and src.suffix.lower() in ('.mp4','.mov','.mkv','.webm'),'local movie required')
    require(dest.suffix.lower()=='.mp4' and not dest.exists() and not dest.is_symlink(),'choose a new .mp4')
    d=json.loads(plan.read_text(encoding='utf-8'))
    total=number(d['seconds'],.05,14400)
    fps=number(d['fps'],1,120)
    meta=probe(src)
    video=[s for s in meta['streams'] if s['codec_type']=='video']
    audio=[s for s in meta['streams'] if s['codec_type']=='audio']
    require(len(video)==1 and len(audio)<=1 and len(meta['streams'])==1+len(audio),'one video, at most one audio and no other tracks')
    v=video[0]
    require(v.get('color_transfer') not in ('smpte2084','arib-std-b67'),'HDR needs a managed pipeline')
    require(abs(float(v.get('duration',meta['format'].get('duration',0)))-total)<=1/fps+.003,'plan/master duration mismatch')
    require(abs(float(v.get('start_time',0)))<=1/fps and (not audio or abs(float(audio[0].get('start_time',0)))<=1/fps),'align timestamps first')
    require(v.get('sample_aspect_ratio','1:1') in ('1:1','N/A'),'use square pixels')
    if audio:
        end=float(audio[0].get('start_time',0))+float(audio[0].get('duration',meta['format'].get('duration',0)))
        require(end<=total+max(.05,1/fps),'audio extends beyond the plan')
    w,h=v['width'],v['height']
    require(w%2==h%2==0 and not any('rotation' in row for row in v.get('side_data_list',[])),'use even dimensions and bake rotation')
    if 'format' in d:
        require(d['format'] in ['9:16','16:9','1:1'],'bad aspect')
        a,b=map(int,d['format'].split(':'))
        require(abs(w-h*a/b)<=2,'plan/master aspect mismatch')
    g=d.get('grade',{})
    require(isinstance(g,dict) and set(g)<={'contrast','brightness','saturation','gamma'},'bad grade')
    vf=[]
    if g:
        c=number(g.get('contrast',1),.6,1.5)
        b=number(g.get('brightness',0),-.25,.25)
        s=number(g.get('saturation',1),0,2)
        y=number(g.get('gamma',1),.5,2)
        vf.append(f'eq=contrast={c}:brightness={b}:saturation={s}:gamma={y}')
    for fx in d.get('fx',[]):
        at,dur=window(fx,total,.16)
        kind=fx['kind']
        if kind=='defocus':
            strength=number(fx.get("sigma",4),.1,40)
            vf.append(f"gblur=sigma={strength}:enable='gte(t,{at})*lt(t,{at+dur})'")
        else:
            require(kind in ['fade-in','fade-out'],'unknown effect')
            vf.append(f'fade=t={kind[5:]}:st={at}:d={dur}')
    cmd=['ffmpeg','-nostdin','-v','error','-n','-protocol_whitelist','file','-i',str(src)]
    graph=['[0:v]'+','.join(vf+['setsar=1'])+'[base]']
    tag='base'
    overlays=d.get('overlays',[])
    for i,ol in enumerate(overlays,1):
        p=(plan.parent/ol['file']).resolve()
        require(not Path(ol['file']).is_absolute() and plan.parent in p.parents and p.is_file() and p.suffix.lower()=='.png','expected local PNG under plan folder')
        with p.open('rb') as f:
            require(f.read(8)==b'\x89PNG\r\n\x1a\n','bad PNG')
        a,dur=window(ol,total,total-ol['at'])
        x,y=number(ol['x'],0,w-1),number(ol['y'],0,h-1)
        m=probe(p)['streams'][0]
        require(x+m['width']<=w and y+m['height']<=h,'overlay outside picture')
        cmd+=['-protocol_whitelist','file','-i',str(p)]
        graph.append(f"[{tag}][{i}:v]overlay={int(x)}:{int(y)}:enable='gte(t,{a})*lt(t,{a+dur})'[v{i}]")
        tag=f'v{i}'
    with tempfile.TemporaryDirectory() as tmp:
        au=[]
        if d.get('cues'):
            wav=Path(tmp)/'events.wav'
            synth(d['cues'],total,wav)
            cmd+=['-i',str(wav)]
            sound=f'[{len(overlays)+1}:a]'
            if audio:
                graph.append(f'[0:a]{sound}amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.93:latency=1[mix]')
                sound='[mix]'
            au=['-map',sound if audio else f'{len(overlays)+1}:a:0','-c:a','aac','-b:a','192k']
        elif audio:
            au=['-map','0:a:0','-c:a','aac','-b:a','192k']
        cmd+=['-filter_complex',';'.join(graph),'-map',f'[{tag}]',*au,'-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)]
        subprocess.run(cmd,check=True)
    meta=probe(dest)
    print(json.dumps({'seconds':float(meta['format']['duration']),'streams':[s['codec_type'] for s in meta['streams']],'cues':len(d.get('cues',[])),'layers':len(overlays)}))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('plan','source','dest'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    render(a.plan.resolve(),a.source.resolve(),a.dest.absolute())
