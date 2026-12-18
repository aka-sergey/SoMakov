"""Tie the reviewed output to its question, revision, witnesses and implementation.
No visual understanding is inferred from machine checks. Run once per target.
"""
import argparse,json,math,hashlib,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'director/scripts'))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import activity
from inspect_camera import audit,sha
from direct import digest

def read(f):return json.loads(Path(f).read_text(encoding='utf-8'))
def valid(b,msg):
    if not b:raise ValueError(msg)
def meaning(x):return isinstance(x,str) and len(x.strip())>2 and any(c.isalnum() for c in x)
def changes(points):
    vectors=[tuple(a-b for a,b in zip(u,v)) for u,v in points]
    return max(math.dist(v,vectors[0]) for v in vectors)

def review(state,file,kind,*,camera=None,observations=None,journal=None):
    valid(state.get('production_allowed') and state.get('intent_type')=='mechanism','resolved explanatory production only')
    witnesses=state['witnesses']
    valid(witnesses and state['review_hash']==digest([state['mechanism'],witnesses,state['master_hash']]),'stale witness list')
    expected={'both':['video','html'],'site':['html']}.get(state['delivery'],[state['delivery']])
    valid(kind in expected,'wrong delivery kind')
    valid(file.is_file() and file.stat().st_size>0,'missing output')
    pending=[];blocked=[];records=[];engine=None
    review_hash=state['review_hash']; final_hash=sha(file)
    blender=state['blender_status'] in ('required','selected')
    if camera:
        valid(blender,'Blender excluded or not selected')
        plan,track,ev=map(Path,camera)
        source=read(plan)
        valid(source.get('timeline',source)==state['timeline'],'wrong timeline')
        engine=audit(plan,track,ev)
        run=read(ev)
        valid(run.get('review_hash')==review_hash,'evidence from another story')
        if state.get('scene_sha256'):valid(state['scene_sha256']==run.get('scene_sha256'),'wrong Blender project')
        if not engine['blend_hash_checked']:pending.append('Recheck saved Blender file.')
        shots=run['observations']
        path=ev.parent/'renders.json'
        rendered=read(path) if path.is_file() else {}
        if rendered:
            valid(isinstance(rendered.get('frames'),dict),'invalid render receipts')
            valid(rendered['track_sha256']==sha(track) and rendered['review_hash']==review_hash,'unrelated render receipts')
        else:pending.append('No rendered samples provided.')
    elif blender:pending.append('Attach the selected Blender run to verify scene and trajectory.')
    reviews=observations or {}
    if reviews:
        valid(reviews.get('artifact_sha256')==final_hash and reviews.get('review_hash')==review_hash,'review does not match artifact or plan')
    if not meaning(reviews.get('inspection')):pending.append('Describe actual viewing method, size and limitations.')
    if kind=='html' and not all(reviews.get(k) is True for k in ('real_browser','action_checked','return_checked')):
        pending.append('Verify action and reset in a real browser.')
    if kind=='video' and not all(reviews.get(k) is True for k in ('decoded','normal_speed','with_required_audio')):
        pending.append('Verify decode, normal-speed viewing and audio requirements.')
    if kind=='still' and reviews.get('reading_order_checked') is not True:pending.append('Review reading order at delivery size.')
    if state['mechanism'].get('label') and reviews.get('label_visible') is not True:pending.append('Verify the visible reconstruction or hypothesis label.')
    for card in witnesses:
        tag=card['id'];actors=card['actors'];item={'id':tag,'scene':card['shot'],'cue':card['cue'],'alternative_test':card['discriminator']}
        observed=reviews.get('links',{}).get(tag,{})
        if camera:
            lo,hi=card.get('interval_frames',[0,1]);event=card.get('event_frame',0)
            valid(0<=lo<=event<hi<=len(shots),'bad witness timing')
            sample=sorted({lo,max(lo,event-1),event,min(hi-1,event+1),hi-1})
            item['sample_indices']=sample
            for i in sample:
                stamp=rendered.get('frames',{}).get(str(i))
                if not stamp:
                    pending.append(f'{tag}: render index {i} missing')
                else:
                    image=ev.parent/('f%05d.png'%i)
                    valid(image.is_file() and sha(image)==stamp,'wrong render at '+str(i))
            states=[o['anchors'] for o in shots[lo:hi]]
            critical=[o['anchors'] for o in shots[max(lo,event-1):min(hi,event+2)]]
            indeterminate=sorted(set(x.get(a,{}).get('state','missing') for x in states for a in actors)-{'clear'})
            item['attention']=indeterminate
            if indeterminate and not meaning(observed.get('visibility_review')):
                pending.append(tag+': inspect loss of visibility across the shot.')
            if any(x.get(a,{}).get('state','missing') in ('missing','offscreen','occluded','unprobed') for x in critical for a in actors):
                if not meaning(observed.get('visible_exception')):blocked.append(tag+': the decisive window may hide a required reference')
            if card['show']=='relative_motion' and kind!='still':
                left,right=actors[:2]
                if all(all('world_center' in x.get(a,{}) for a in (left,right)) for x in states):
                    delta=changes([(x[left]['world_center'],x[right]['world_center']) for x in states])
                    item['relative_center_change']=delta
                    if not math.isfinite(delta) or delta<=1e-8:
                        blocked.append(tag+': no relative centre motion. Bind real moving markers or use a different witness type.')
                else:pending.append(tag+': no measured scene positions')
        if observed.get('contradiction') is True:blocked.append(tag+': visible result supports a conflicting interpretation')
        if not all(meaning(observed.get(k)) for k in ('where','seen','alternative_excluded')):
            pending.append(tag+': record the visible change and why it distinguishes the alternative.')
        if card.get('time_change') and not observed.get('time_label_visible'):pending.append(tag+': review time label.')
        records.append(item)
    modules=[]
    if journal:
        history=activity.read_log(journal,state)
        required=list(dict.fromkeys(state['load']+['researcher','mechanism-analyst','cinematographer','visual-qa']))
        if blender and 'studio-3d' not in required:required.append('studio-3d')
        current=list(activity.latest(history,state).values())
        modules=list(dict.fromkeys(r['module'] for r in current))
        if blender and not any('blender' in r and r['module']=='studio-3d' for r in current):
            pending.append('Missing logged Blender artifact.')
        elif blender and camera:
            candidates=set(rendered.get('frames',{}).values())|{run['sha256']}
            valid(any(r.get('sha256') in candidates and r['module']=='studio-3d' and r.get('blender')==run['blender'] for r in current),
                'recorded Blender proof and evaluated project differ')
        for name in required:
            if name not in modules:pending.append('No current recorded result from '+name)
        if not any(r['module']=='visual-qa' and r.get('sha256')==final_hash for r in current):
            pending.append('QA log must identify this output digest.')
    else:pending.append('No activity log supplied.')
    return dict(status='rework' if blocked else ('needs_review' if pending else 'internal_checks_recorded'),
        review_hash=review_hash,artifact_sha256=final_hash,kind=kind,other_targets=[t for t in expected if t!=kind],
        measured=records,recorded_modules=modules,blocked=blocked,pending=pending,
        limits='This file checks references and recorded observations. It cannot certify facts, perception, audience understanding or actual skill reasoning.',
        audience='not tested by this script')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('state','artifact','out'):p.add_argument(key,type=Path)
    p.add_argument('--kind',choices=['html','video','still'],required=True)
    p.add_argument('--camera',type=Path,nargs=3,metavar=('PLAN','TRACK','EVALUATION'))
    p.add_argument('--journal',type=Path);p.add_argument('--review',type=Path)
    a=p.parse_args()
    result=review(read(a.state),a.artifact,a.kind,camera=a.camera,journal=a.journal,observations=read(a.review) if a.review else None)
    with a.out.open('x',encoding='utf-8') as fp:json.dump(result,fp,ensure_ascii=False,indent=2,allow_nan=False)
    print(json.dumps(result,ensure_ascii=False))
    if result['blocked']:sys.exit(2)
    if result['pending']:sys.exit(3)
if __name__=='__main__':
    try:main()
    except (ValueError,TypeError,KeyError,AttributeError,OSError,IndexError) as e:sys.exit(str(e))
