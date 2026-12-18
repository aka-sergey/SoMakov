import json,sys,math
from pathlib import Path
src=Path(__file__).parent
doc=json.loads(Path(sys.argv[1]).read_text())
# Keep private filenames and provenance records out of the audience HTML.
doc={k:doc[k] for k in ('name','root','source','joints') if k in doc}
links={doc['root']};names=set()
if not 1<=len(doc['joints'])<=5000:sys.exit('Bad joint count')
for j in doc['joints']:
    if (j['parent'] not in links or j['child'] in links or j['name'] in names
        or j['type'] not in ('fixed','prismatic','revolute','continuous')
        or not math.isfinite(j['lo']) or not math.isfinite(j['hi']) or j['hi']<j['lo']
        or not all(len(j[k])==3 and all(map(math.isfinite,j[k])) for k in ('axis','xyz','rpy'))
        or not math.isclose(math.hypot(*j['axis']),1,abs_tol=1e-6)):sys.exit('Invalid joint')
    links.add(j['child']);names.add(j['name'])
doc['title']=sys.argv[3] if len(sys.argv)>3 else doc['name']
if not any(j['type']!='fixed' for j in doc['joints']):sys.exit('No movable joints')
html=(src/'viewer.html').read_text().replace('/*FK*/',(src/'fk.js').read_text()).replace('/*MODEL*/',json.dumps(doc,ensure_ascii=True,allow_nan=False).replace('<',r'\u003c'))
with open(sys.argv[2],'x',encoding='utf8') as f:f.write(html)
