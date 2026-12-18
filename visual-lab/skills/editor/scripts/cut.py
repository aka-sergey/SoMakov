"""Assemble timed local SDR clips. No implicit audio removal or caption loss."""
import argparse, json, math, os, runpy, subprocess, sys, tempfile
from fractions import Fraction
from pathlib import Path


def probe(f):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-protocol_whitelist','file',
        '-show_streams','-of','json',str(f)]))['streams']


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--audio',action='store_true')
    parser.add_argument('--sidecar',type=Path)
    parser.add_argument('--width',type=int)
    args=parser.parse_args()
    plan,out=args.plan.resolve(),args.output.absolute()
    if out.exists() or out.is_symlink() or out.suffix.lower()!='.mp4':
        raise ValueError('choose a new MP4')
    d=json.loads(plan.read_text(encoding='utf-8'))
    fps=d['fps']
    w,h={'9:16':(1080,1920),'16:9':(1920,1080),'1:1':(1080,1080)}[d['format']]
    if args.width is not None:
        if not 160<=args.width<=4096 or args.width%2:
            raise ValueError('even width 160..4096')
        w,h=args.width,2*round(args.width*h/(2*w))
        if w*h>8500000:
            raise ValueError('frame too large')
    if type(fps)!=int or not 1<=fps<=120 or not 1<=len(d['shots'])<=32:
        raise ValueError('check frame rate or split into batches of up to 32 clips')
    if any('camera_plan' in s for s in d['shots']):
        timing=runpy.run_path(str(Path(__file__).resolve().parents[2]/'screenwriter/scripts/timing.py'))
        timing['timeline'](d)
    if args.sidecar:
        # Use the same frame clock that generated the sidecar. It remains separate.
        timing=runpy.run_path(str(Path(__file__).resolve().parents[2]/'screenwriter/scripts/timing.py'))
        expected=timing['srt'](d,timing['timeline'](d))
        if args.sidecar.read_text(encoding='utf-8')!=expected:
            raise ValueError('stale or unrelated caption sidecar')
    cmd=['ffmpeg','-v','error','-nostdin','-n']
    graph=[]
    t=Fraction()
    ids=set()
    got_audio=False
    for i,s in enumerate(d['shots']):
        key=s['id']
        if not isinstance(key,str) or not key.strip() or key in ids:
            raise ValueError('invalid shot id')
        if s.get('text') and not (s.get('burned') or args.sidecar):
            raise ValueError('pending captions, provide --sidecar or burn first')
        ids.add(key)
        f=(plan.parent/s['file']).resolve()
        if not f.is_file() or f.suffix.lower() not in ('.mp4','.mov','.mkv','.webm'):
            raise ValueError('local clips only')
        streams=probe(f)
        video=[x for x in streams if x['codec_type']=='video']
        audio=[x for x in streams if x['codec_type']=='audio']
        if len(video)!=1 or len(audio)>1 or len(streams)!=1+len(audio):
            raise ValueError('one video and at most one audio track required')
        if audio and not args.audio:
            raise ValueError('audio found, explicitly choose --audio')
        if s.get('voice') and not (audio and s.get('voiceRecorded') is True):
            raise ValueError('narration must be confirmed in the clip')
        v=video[0]
        if v.get('color_transfer') in ('smpte2084','arib-std-b67') or v.get('sample_aspect_ratio','1:1') not in ('1:1','N/A'):
            raise ValueError('normalize to square-pixel SDR first')
        if audio and abs(float(audio[0].get('start_time',0))-float(v.get('start_time',0)))>1/fps:
            raise ValueError('align audio and video before editing')
        start=float(s.get('start',0))
        begin=round(t*fps)
        length=Fraction(str(s['seconds']))
        t+=length
        end=round(t*fps)
        n=end-begin
        if n<1 or length*fps<1 or not math.isfinite(start) or start<0 or start+n/fps>float(v.get('duration','inf'))+0.001:
            raise ValueError('invalid clip length for '+key)
        cmd+=['-protocol_whitelist','file','-ss',str(start),'-i',str(f)]
        graph.append(f'[{i}:v:0]fps={fps},trim=end_frame={n},setpts=PTS-STARTPTS,scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p[v{i}]')
        if args.audio:
            got_audio|=bool(audio)
            samples=round(Fraction(end*48000,fps))-round(Fraction(begin*48000,fps))
            src=f'[{i}:a:0]aresample=48000:first_pts=0,aformat=sample_fmts=fltp:channel_layouts=stereo,apad' if audio else 'anullsrc=r=48000:cl=stereo'
            graph.append(f'{src},atrim=end_sample={samples},asetpts=N/SR/TB[a{i}]')
    if t!=Fraction(str(d['seconds'])):
        raise ValueError('duration mismatch')
    count=len(ids)
    graph.append(''.join(f'[v{x}]' for x in range(count))+f'concat=n={count}:v=1:a=0,setpts=N/({fps}*TB)[v]')
    au=[]
    if args.audio:
        if not got_audio:
            raise ValueError('no audio found')
        graph.append(''.join(f'[a{x}]' for x in range(count))+f'concat=n={count}:v=0:a=1[a]')
        au=['-map','[a]','-c:a','aac','-b:a','192k']
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dest=Path(tmp)/'master.mp4'
        subprocess.run(cmd+['-filter_complex',';'.join(graph),'-map','[v]',*au,'-c:v','libx264','-preset','veryfast','-crf','17','-r',str(fps),'-movflags','+faststart',str(dest)],check=True)
        streams=probe(dest)
        stream=streams[0]
        if int(stream['nb_frames'])!=round(t*fps) or Fraction(stream['avg_frame_rate'])!=fps:
            raise ValueError('frame count or rate mismatch')
        if args.audio and (len(streams)!=2 or streams[1]['codec_type']!='audio' or abs(float(streams[1]['duration'])-round(t*fps)/fps)>.03):
            raise ValueError('output audio mismatch')
        os.link(dest,out)
        print(stream['nb_frames'],'frames', 'with audio' if args.audio else 'silent', 'plus separate SRT' if args.sidecar else '')


if __name__=='__main__':
    try:main()
    except (ValueError,TypeError,KeyError,OSError,ZeroDivisionError,AttributeError,OverflowError,subprocess.CalledProcessError) as e:
        sys.exit(str(e))
