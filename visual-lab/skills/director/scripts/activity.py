"""One local, operator-recorded activity journal per answered Director request."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
from urllib.parse import urlparse
from datetime import datetime, timezone


def require(ok, message):
    if not ok:
        raise ValueError(message)


def checksum(path):
    require(path.is_file() and path.stat().st_size > 0, 'missing or empty artifact')
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 512), b''):
            h.update(chunk)
    return h.hexdigest()


def read_log(path, state):
    entries = []
    if path.exists():
        for line in path.read_text(encoding='utf-8').splitlines():
            row = json.loads(line)
            require(row['request'] == state['request_id'] and row['intake'] == state['intake_hash'],
                    'use a fresh log for this interview')
            entries.append(row)
    return entries


def evidence(a, state, row):
    require(a.file or a.source or (a.note and a.note.strip()), 'provide evidence')
    if a.file:
        row.update(file=a.file.name, sha256=checksum(a.file))
    if a.source:
        u=urlparse(a.source)
        require(u.scheme in ('http','https') and u.hostname and not u.username and not u.password, 'public reference expected')
        row['source']=a.source
    if a.note:
        row['note']=a.note.strip()
    if a.blender_log:
        require(state['blender_status'] in ('selected','required'), 'Blender not selected')
        require(a.file and a.blender_log.is_file() and a.blender_log.resolve()!=a.file.resolve(),
                'Blender artifact and distinct log required')
        with a.blender_log.open(encoding='utf-8', errors='replace') as source:
            for line in source:
                try:
                    record=json.loads(line.strip())
                except ValueError:
                    continue
                if (isinstance(record,dict) and record.get('sha256')==row['sha256']
                        and isinstance(record.get('blender'),str) and record['blender'].strip()
                        and isinstance(record.get('operation'),str) and record['operation'].strip()):
                    row.update(blender=record['blender'],operation=record['operation'],log_sha256=checksum(a.blender_log))
                    return
        raise ValueError('no matching Blender operation and output hash in log')


def module_file(name):
    import re
    root=Path(__file__).resolve().parents[2]
    require(isinstance(name,str) and re.fullmatch(r'[a-z][a-z0-9-]*',name),'invalid role')
    file=root/name/'SKILL.md'
    require(file.is_file() and file.resolve()==file and file.stat().st_size>0,'unavailable skill')
    return file

def latest(rows,state):
    fingerprint=state.get('review_hash') or state.get('master_hash')
    hits={}
    for row in rows:
        role=row['module']
        if state.get('policy') in ('4.3','4.4'):
            if row.get('revision')!=fingerprint:continue
            if row.get('skill_sha256')!=checksum(module_file(role)):continue
        if row.get('event')=='done':hits[role]=row
        else:hits.pop(role,None)
    return hits

def run(args=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('state',type=Path)
    parser.add_argument('journal',type=Path)
    subs=parser.add_subparsers(dest='event',required=True)
    for event in ('enter','done','failed','report'):
        p=subs.add_parser(event)
        if event=='enter':
            p.add_argument('module')
        if event!='report':
            p.add_argument('detail')
        if event=='done':
            p.add_argument('--file',type=Path)
            p.add_argument('--source')
            p.add_argument('--note')
            p.add_argument('--blender-log',type=Path)
    subs.add_parser('next')
    subs.add_parser('packet').add_argument('module',nargs='?')
    a=parser.parse_args(args)
    d=json.loads(a.state.read_text(encoding='utf-8'))
    require(d.get('policy') in ('4.1','4.2','4.3','4.4') and d.get('state') in ('develop','plan','preview','final')
            and (d.get('production_allowed') or d.get('state') in ('develop','plan'))
            and d.get('request_id') and d.get('intake_hash'), 'current answered interview required')
    if d.get('policy')=='4.4':
        choice=d.get('workflow') or {}
        require(choice.get('request_id')==d['request_id'] and (choice.get('choice')=='skip' or
                (choice.get('choice')=='start' and choice.get('diagram_hash'))), 'route choice missing')
    require(a.state.resolve()!=a.journal.resolve() and not a.journal.is_symlink(),'use a separate local journal')
    rows=read_log(a.journal,d)
    active=rows[-1]['module'] if rows and rows[-1]['event']=='enter' else None
    fingerprint=d.get('review_hash') or d.get('master_hash')
    hits=latest(rows,d)
    pending=[m for m in d['load'] if m not in hits]
    if a.event in ('next','packet'):
        role=getattr(a,'module',None) or active or next(iter(pending),None)
        require(not role or role in d['load'] or (active=='director' and role==active),'unplanned module')
        require(not active or role==active,'finish the active module first')
        notes={n['module']:n['task'] for n in d.get('route_notes',[])}
        packet=dict(request=d['request_id'],phase=d['state'],revision=fingerprint,
            module=role,active=active,remaining=pending,
            task=notes.get(role) or d.get('internal_work',[]),production_allowed=d['production_allowed'])
        if role and a.event=='packet':
            file=module_file(role)
            packet.update(skill_sha256=checksum(file),instructions=file.read_text(encoding='utf-8'),
              evidence=d.get('witnesses',[]),scenes=d.get('operator',[]),blender=d['blender_status'],
              available_inputs=list(hits.values()),status='loaded_only')
        return packet
    if a.event=='report':
        completed=list(hits.values())
        used=list(dict.fromkeys(r['module'] for r in completed))
        blender=[r for r in completed if 'blender' in r]
        outdated=[r['module'] for r in rows if r['event']=='done' and r.get('revision') and r.get('revision')!=fingerprint]
        return dict(request=d['request_id'],active=active,completed=used,stale_revisions=outdated,
                    planned_without_result=[m for m in d['load'] if m not in used],
                    failed=[r for r in rows if r['event']=='failed'],evidence=completed,
                    blender_choice=d['blender_choice'],blender_evidence=bool(blender),
                    missing_blender_proof=d['blender_status'] in ('required','selected') and not blender)
    require(a.detail.strip(),'detail required')
    row=dict(request=d['request_id'],intake=d['intake_hash'],event=a.event,
             time=datetime.now(timezone.utc).isoformat(),detail=a.detail.strip())
    if a.event=='enter':
        require(not active,'finish the active module first')
        require(a.module=='director' or a.module in d['load'],'module is outside this route')
        row['module']=a.module
        if d.get('policy') in ('4.3','4.4'):
            entry=module_file(a.module)
            require(entry.parent.parent==Path(__file__).resolve().parents[2] and entry.is_file(),'unavailable skill')
            row['skill_sha256']=checksum(entry)
    else:
        require(active,'no active module')
        row['module']=active
        require(rows[-1].get('revision')==fingerprint or 'revision' not in rows[-1],'finish the step before revising the plan')
        if 'skill_sha256' in rows[-1]:
            row['skill_sha256']=rows[-1]['skill_sha256']
            if a.event=='done':require(row['skill_sha256']==checksum(module_file(active)),'role changed, repeat step')
        if a.event=='done':
            evidence(a,d,row)
    if d.get('policy') in ('4.3','4.4'):row['revision']=fingerprint
    with a.journal.open('a',encoding='utf-8') as stream:
        stream.write(json.dumps(row,ensure_ascii=False)+'\n')
    return row


if __name__=='__main__':
    try:
        print(json.dumps(run(),ensure_ascii=False,indent=2))
    except (ValueError,OSError,KeyError,TypeError) as err:
        sys.exit(str(err))
