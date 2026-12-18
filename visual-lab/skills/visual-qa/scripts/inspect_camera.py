"""Audit a Visual Lab trajectory against Blender observations. No scene execution.
python3 inspect_camera.py plan.json track.json blender/evaluated.json NEW.json [--video file.mp4 --sheet NEW.png]
Intervals are zero-based and end-exclusive. Optional camera_plan.critical_frames is an absolute interval.
"""
import argparse, hashlib, json, math, subprocess, sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 512), b''):
            h.update(chunk)
    return h.hexdigest()


def ranges(indices):
    result = []
    for i in indices:
        if result and result[-1][1] == i:
            result[-1][1] += 1
        else:
            result.append([i, i + 1])
    return result


def audit(plan_path, track_path, evaluation):
    source, track, run = [json.loads(p.read_text(encoding='utf-8')) for p in (plan_path, track_path, evaluation)]
    plan = source.get('timeline', source)
    check(sha(plan_path) == track['source_sha256'] == run['source_sha256'], 'source hash mismatch')
    check(sha(track_path) == run['track_sha256'], 'track hash mismatch')
    blend = evaluation.parent / 'camera.blend'
    if blend.is_file():
        check(sha(blend) == run['sha256'], 'camera.blend hash mismatch')
    fps = plan['fps']
    check(type(fps) is int and fps > 0 and fps == track['fps'] == run['scene_fps']
          and track['format'] == plan['format'], 'clock or format mismatch')
    poses, obs = track['frames'], run['observations']
    n = round(Fraction(str(plan['seconds'])) * fps)
    check(0 < n == len(poses) == len(obs) == track['count'] == run['frames'], 'frame count mismatch')
    shots = plan.get('shots') or [dict(id='main', seconds=plan['seconds'])]
    check(len(shots) == len(track['intervals']), 'shot count mismatch')
    elapsed, largest = Fraction(), 0.0
    report, warnings, counts, samples = [], [], Counter(), set()
    for shot, interval in zip(shots, track['intervals']):
        cp, name = shot.get('camera_plan', {}), shot['id']
        a = round(elapsed * fps)
        elapsed += Fraction(str(shot['seconds']))
        b = round(elapsed * fps)
        check(a < b <= n and interval == dict(id=name, first=a, endExclusive=b)
              and cp.get('interval_frames', [a,b]) == [a,b], 'interval mismatch: ' + name)
        event = cp.get('event_frame')
        if event is None:
            event = (a + b - 1) // 2
            if n > 1:
                warnings.append(name + ' has no declared event, sampled midpoint')
        check(type(event) is int and a <= event < b, 'event outside shot: ' + name)
        for field, units in [('event_offset', fps), ('event_p', b - a - 1)]:
            if field in cp:
                check(event == a + round(Fraction(str(cp[field])) * units), 'stale event: ' + name)
                break
        lo, hi = cp.get('critical_frames', [a,b])
        check(type(lo) is int and type(hi) is int and a <= lo <= event < hi <= b, 'bad critical interval: ' + name)
        anchors = cp.get('anchors', [])
        check(isinstance(anchors, list) and all(isinstance(k,str) and k for k in anchors)
              and len(anchors) == len(set(anchors)), 'bad anchors: ' + name)
        if not anchors:
            warnings.append(name + ' has no anchors')
        per, critical, problems, around = Counter(), Counter(), defaultdict(list), []
        for i in range(a,b):
            p, o = poses[i], obs[i]
            check(p['i'] == i == o['i'] and p['shot'] == name == o['shot'], 'frame identity mismatch at '+str(i))
            lens = o['lens']
            check(0 < lens < math.inf and 0 <= o['error'] < .0005, 'bad Blender error or lens at '+str(i))
            # camera_track.py fixes vertical sensor height at 24 mm.
            delta = [o['error'], math.dist(o['eye'],p['position']), math.dist(o['up'],p['up']),
                     abs(o['focus']-p['focus'])/max(1,p['focus']),
                     abs(math.degrees(2*math.atan(12/lens))-p['fov'])]
            check(all(0 <= d < .0005 for d in delta) and o['dof'] == (p['aperture']>0), 'pose mismatch at '+str(i))
            largest = max(largest, *delta)
            states = {}
            for key in anchors:
                item = o.get('anchors',{}).get(key,{})
                state = item.get('state','unprobed')
                check(state in ('clear','partial','missing','unconfirmed','offscreen','occluded','unprobed'),
                      'unknown visibility state at '+str(i))
                if state in ('clear','partial'):
                    xy = item.get('xy',[])
                    check(len(xy)==2 and all(0<=v<=1 for v in xy), 'bad projection at '+str(i))
                per[state] += 1
                if lo <= i < hi:
                    critical[state] += 1
                if state != 'clear':
                    problems[(key,state)].append(i)
                states[key] = state
            if abs(i-event)<=1:
                around.append(dict(frame=i, anchors=states))
                samples.add(i)
        if problems:
            warnings.append(name + ' requires inspection of anchor visibility')
        counts.update(per)
        report.append(dict(shot=name,move=cp.get('move'),interval_frames=[a,b],event_frame=event,
                           critical_frames=[lo,hi],critical_counts=critical,all_counts=per,event_samples=around,
                           review=[dict(anchor=k,state=v,intervals=ranges(seq)) for (k,v),seq in problems.items()],
                           evidence=cp.get('evidence'),misread=cp.get('misread'),fallback=cp.get('fallback')))
    check(elapsed == Fraction(str(plan['seconds'])), 'duration mismatch')
    if run.get('visibility','skipped')=='skipped':
        warnings.append('visibility probes skipped')
    return dict(status='needs_review' if warnings else 'technical_checks_only',viewer_tested=False,
                scope='Sampled poses and ray visibility only. Check silhouettes, overlays, focus, motion and meaning in the final output.',
                source_sha256=track['source_sha256'],track_sha256=run['track_sha256'],evaluation_sha256=sha(evaluation),
                blend_hash_checked=blend.is_file(),blender=run['blender'],visibility=run.get('visibility'),fps=fps,
                frames=n,max_error=largest,anchor_counts=counts,warnings=warnings,sample_indices=sorted(samples),shots=report)


def sheet(video, out, report):
    check(video.is_file() and out.suffix.lower()=='.png' and not out.exists() and not out.is_symlink(),'choose local video and a new PNG')
    args=['-protocol_whitelist','file']
    info=json.loads(subprocess.check_output(['ffprobe','-v','error',*args,'-select_streams','v:0','-count_frames',
                '-show_entries','stream=nb_read_frames,avg_frame_rate','-of','json',str(video.resolve())]))['streams'][0]
    check(int(info['nb_read_frames'])==report['frames'] and Fraction(info['avg_frame_rate'])==report['fps'],'video clock mismatch')
    indices=report['sample_indices']
    check(0<len(indices)<=240,'use a shorter review segment for a sheet above 240 samples')
    cols=3 if len(indices)<=30 else 9
    rows=(len(indices)+cols-1)//cols
    select='+'.join('eq(n,'+str(i)+')' for i in indices)
    graph=f"select='{select}',scale=240:320:force_original_aspect_ratio=decrease,pad=240:320:(ow-iw)/2:(oh-ih)/2,setsar=1,tile={cols}x{rows}"
    subprocess.run(['ffmpeg','-nostdin','-v','error','-n',*args,'-i',str(video.resolve()),'-map','0:v:0',
                    '-vf',graph,'-frames:v','1',str(out.resolve())],check=True)
    check(out.is_file() and out.stat().st_size>64,'missing sheet')
    report.update(video_sha256=sha(video),sheet_sha256=sha(out),sheet_columns=cols)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('plan','track','evaluation','out'):
        parser.add_argument(key,type=Path)
    parser.add_argument('--video',type=Path)
    parser.add_argument('--sheet',type=Path)
    a=parser.parse_args()
    check(not a.out.exists() and not a.out.is_symlink(),'choose a new report file')
    check(bool(a.video)==bool(a.sheet),'use --video and --sheet together')
    report=audit(a.plan,a.track,a.evaluation)
    if a.video:
        sheet(a.video,a.sheet,report)
    with a.out.open('x',encoding='utf-8') as f:
        json.dump(report,f,indent=2,ensure_ascii=False,allow_nan=False)
    print(json.dumps({k:report[k] for k in ('frames','max_error','status','anchor_counts','viewer_tested')}))


if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,TypeError,KeyError,IndexError,subprocess.CalledProcessError) as err:
        sys.exit(str(err))
