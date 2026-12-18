"""One project, one unit. No network or provider credentials."""
import hashlib,json,sqlite3,sys
from pathlib import Path
def amount(x):
    if not x.isdecimal() or int(x)>10**12: raise ValueError('nonnegative integer units only')
    return int(x)
def forecast(statepath,costpath):
    state=json.loads(Path(statepath).read_text(encoding="utf-8"))
    costs=json.loads(Path(costpath).read_text(encoding="utf-8"))
    if state['state'] not in ('preview','final') or state.get('critical_gaps'):
        raise ValueError('resolve brief first')
    ids=[s['id'] for s in state['timeline']['shots']]
    if not ids or len(ids)!=len(set(ids)) or set(ids)!=set(state['shot_hashes']):
        raise ValueError('expected complete Director state')
    requested=set(state['refresh'])
    reuse=costs.get('reuse',{})
    if not isinstance(reuse,dict) or not isinstance(costs['maximum'],dict) or not requested.issubset(ids):
        raise ValueError('invalid forecast')
    due=[]
    total=0
    for key in ids:
        # A previous shot hash alone is insufficient proof that an output exists.
        if key not in requested and key in reuse:
            record=reuse[key]
            if record['shot_hash']==state['shot_hashes'][key]:
                src=Path(costpath).resolve().parent/record['file']
                if src.is_file() and src.stat().st_size:
                    h=hashlib.sha256()
                    with src.open('rb') as f:
                        for block in iter(lambda:f.read(1024*1024),b''):
                            h.update(block)
                    if h.hexdigest()==record['sha256']:
                        continue
        maximum=costs['maximum'].get(key)
        if type(maximum)!=int or not 0<=maximum<=10**12:
            raise ValueError('unknown maximum for '+key)
        total+=maximum
        due.append(key)
    return costs['unit'],total,due

def main(path,action,*args):
    p=Path(path).resolve()
    if action=='quote':
        expected,total,due=forecast(*args)
    if action in ('status','pending') and args:raise ValueError('unexpected argument')
    if action=='init':
        unit,limit=args
        if not unit.strip():raise ValueError('unit required')
        cap=amount(limit)
        p.touch(exist_ok=False)
    db=sqlite3.connect(p.as_uri()+'?mode=rw',uri=True,timeout=10)
    with db:
        db.execute('BEGIN IMMEDIATE')
        if action=='init':
            db.execute('CREATE TABLE project(unit TEXT, cap INTEGER)')
            db.execute('INSERT INTO project VALUES (?,?)',(unit,cap))
            db.execute('CREATE TABLE jobs(id TEXT PRIMARY KEY, held INTEGER, actual INTEGER)')
        unit,cap=db.execute('SELECT * FROM project').fetchone()
        def totals():
            return db.execute('SELECT coalesce(sum(actual),0),coalesce(sum(case when actual is null then held else 0 end),0) FROM jobs').fetchone()
        used,held=totals()
        if action=='quote':
            if expected!=unit:raise ValueError('unit mismatch')
        elif action=='limit':
            cap=amount(args[0])
            if cap<used+held:raise ValueError('below committed total')
            db.execute('UPDATE project SET cap=?',(cap,))
        elif action in ('reserve','settle'):
            if len(args)==3:
                key,val,expected=args
                if expected!=unit:raise ValueError('unit mismatch')
            else:key,val=args
            val=amount(val)
            if not key.strip():raise ValueError('missing job ID')
            if action=='reserve':
                if val<=0 or val+used+held>cap:raise ValueError('reservation refused')
                db.execute('INSERT INTO jobs VALUES (?,?,NULL)',(key,val))
            elif db.execute('UPDATE jobs SET actual=? WHERE id=? AND actual IS NULL',(val,key)).rowcount!=1:
                raise ValueError('unknown or finalized job')
        elif action not in ('init','status','pending'):raise ValueError('unknown action')
        used,held=totals()
        result=dict(unit=unit,limit=cap,spent=used,reserved=held,available=cap-used-held)
        if action=='quote':
            result.update(remaining_maximum=total,needs_work=due,fits=total<=result['available'],reservation=False)
        if action=='pending':
            result['pending']=[dict(id=k,maximum=v) for k,v in db.execute('SELECT id,held FROM jobs WHERE actual IS NULL ORDER BY id')]
    print(json.dumps(result,ensure_ascii=False))
    if action=='quote' and not result['fits']:sys.exit('forecast exceeds available funds')
    if result['available']<0:sys.exit('OVER LIMIT: suspend spending')
if __name__=='__main__':
    try:main(*sys.argv[1:])
    except (ValueError,TypeError,IndexError,KeyError,AttributeError,sqlite3.Error,OSError) as e:sys.exit(str(e))
