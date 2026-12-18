"""Verify local media against optional delivery requirements. Writes one new review sheet."""
import argparse, json, math, re, subprocess, sys
from fractions import Fraction
from pathlib import Path

def check(a):
    if not a.file.is_file() or a.sheet.exists() or a.sheet.is_symlink() or a.sheet.suffix.lower()!='.png':
        raise ValueError('Use a local video and a new PNG path')
    src=str(a.file.resolve())
    data=json.loads(subprocess.check_output(['ffprobe','-v','error','-protocol_whitelist','file','-show_streams','-show_format','-of','json',src]))
    v=next((x for x in data['streams'] if x['codec_type']=='video' and not x.get('disposition',{}).get('attached_pic')),None)
    if not v: raise ValueError('No video stream')
    audio=any(x['codec_type']=='audio' for x in data['streams'])
    duration=float(v.get('duration') or data['format']['duration'])
    fps=float(Fraction(v['avg_frame_rate']))
    if duration<=0 or not math.isfinite(duration) or fps<=0: raise ValueError('Invalid timing')
    ratio=Fraction(v['width'],v['height'])
    sar=v.get('sample_aspect_ratio')
    if sar and sar not in ('N/A','0:1'): ratio*=Fraction(sar.replace(':','/'))
    for side in v.get('side_data_list',[]):
        if abs(side.get('rotation',0))%180==90: ratio=1/ratio
    errors=[]
    frames=int(v['nb_frames']) if v.get('nb_frames','N/A')!='N/A' else None
    peak=None
    def timing(seconds,rate,aspect,prefix):
        for value in (seconds,rate):
            if value is not None and not (float(value)>0 and math.isfinite(float(value))): raise ValueError('expected positive finite timing')
        if aspect and Fraction(aspect.replace(':','/'))!=ratio: errors.append(prefix+'ratio')
        if rate is not None and abs(float(rate)-fps)>.01: errors.append(prefix+'fps')
        if seconds is not None and abs(float(seconds)-duration)>1/fps+.001: errors.append(prefix+'duration')
    timing(a.seconds,a.fps,a.ratio,'')
    if a.plan:
        plan=json.loads(a.plan.read_text(encoding='utf-8'))
        timing(plan['seconds'],plan['fps'],plan['format'],'plan_')
        expected=round(Fraction(str(plan['seconds']))*Fraction(str(plan['fps'])))
        if expected<1: raise ValueError('empty plan')
        if plan.get('shots') and sum(Fraction(str(s['seconds'])) for s in plan['shots'])!=Fraction(str(plan['seconds'])):
            errors.append('plan_shot_total')
        if frames is None:
            frames=int(subprocess.check_output(['ffprobe','-v','error','-protocol_whitelist','file','-select_streams',str(v['index']),'-count_frames','-show_entries','stream=nb_read_frames','-of','csv=p=0',src]))
        if expected!=frames: errors.append('plan_frame_count')
    ff=['ffmpeg','-nostdin','-v','error','-xerror','-n']
    inp=['-protocol_whitelist','file','-i',src]
    if (a.audio or a.audible) and not audio: errors.append('audio')
    if a.decode:
        subprocess.run(ff+inp+['-map','0:'+str(v['index']),'-map','0:a?','-f','null','-'],check=True)
    if a.audible and audio:
        result=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-nostats','-xerror',*inp,'-map','0:a:0','-af','volumedetect','-f','null','-'],capture_output=True,text=True,check=True)
        values=re.findall(r'max_volume:\s*(-?[\d.]+)\s+dB',result.stderr)
        peak=float(values[-1]) if values else None
        if peak is None or peak<=-90: errors.append('silent_or_unmeasurable')
    end=max(0,duration-1/fps-.0001)
    cmd=ff.copy()
    for t in (0,end/2,end):
        cmd+=['-ss',str(t),*inp]
    graph=''.join(f'[{i}:{v["index"]}]trim=end_frame=1,setpts=PTS-STARTPTS,scale=360:360:force_original_aspect_ratio=decrease,pad=360:360:(ow-iw)/2:(oh-ih)/2,setsar=1[s{i}];' for i in range(3))
    subprocess.run(cmd+['-filter_complex',graph+'[s0][s1][s2]hstack=inputs=3','-frames:v','1',str(a.sheet.resolve())],check=True)
    if not a.sheet.is_file() or not a.sheet.stat().st_size: raise ValueError('Missing sheet')
    print(json.dumps(dict(width=v['width'],height=v['height'],display_ratio=str(ratio),seconds=duration,fps=fps,frames=frames,audio=audio,peak_dbfs=peak,decoded=a.decode,mismatches=errors)))
    return int(bool(errors))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',type=Path)
    p.add_argument('sheet',type=Path)
    p.add_argument('--seconds',type=float)
    p.add_argument('--ratio')
    p.add_argument('--fps',type=float)
    p.add_argument('--audio',action='store_true',help='require an audio stream')
    p.add_argument('--audible',action='store_true',help='require audio with a peak above -90 dBFS')
    p.add_argument('--decode',action='store_true',help='decode every video and audio frame')
    p.add_argument('--plan',type=Path,help='check frame count, timing and aspect against a final timeline')
    try: sys.exit(check(p.parse_args()))
    except (ValueError,TypeError,KeyError,OSError,ArithmeticError,subprocess.CalledProcessError) as e:
        sys.exit('Video check could not complete: '+str(e))
