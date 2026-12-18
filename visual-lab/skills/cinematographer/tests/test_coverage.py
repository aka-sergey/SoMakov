"""Production-free physical and editorial tests. No assets, external services or camera engine required."""
from pathlib import Path
import sys,unittest,copy,math
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from blocking import prepare,pixels,Need

def brief(**plan):
    cp=dict(intent='contact',anchors=['gate','guide'],question='Какой паз занят?',
        misread='Нужный паз заслонён корпусом',evidence='Полоса света у второго паза',fallback='Отметить проём сверху')
    cp.update(plan)
    return dict(output='video',format='9:16',fps=24,cinematography=dict(control='auto',
        base=dict(yaw=0,pitch=0,span=1.,target=[0,0,0],fov=45)),
        intake={'answers':{'camera':'Камера на тебе'}},shots=[dict(id='A',seconds=2,visual='Вход в паз',camera_plan=cp)])

def pair():
    return dict(ids=['gate','guide'],points=[[0,-.08,0],[0,.08,0]],width=360,min_px=8,margin=.05)

def plan(**fields):
    return prepare(brief(**fields))[0]['camera_plan']

class Coverage(unittest.TestCase):
    def test_fixed_alternative(self):
        c=plan()
        self.assertEqual(c['move'],'Profile')
        self.assertEqual(c['coverage']['fixed_options'][1]['move'],'TopDown')
        self.assertIn(c['evidence'],c['reason'])
        self.assertTrue(c['coverage']['requires_image_review'])

    def test_axis(self):
        self.assertEqual(plan(staging={'axis':'plane'})['camera'][0]['pitch'],90)
        self.assertEqual(plan(staging={'axis':'height'})['camera'][0]['pitch'],0)
        self.assertEqual(plan(staging={'axis':'depth'})['move'],'ThreeQuarter')

    def test_two_points_overlap_in_profile(self):
        c=plan(staging={'pair':pair()})
        self.assertEqual(c['move'],'TopDown')
        self.assertEqual(c['coverage']['event_estimate']['gap_px'],102.4)
        self.assertFalse(c['coverage']['fixed_options'][1]['estimate']['fit'])

    def test_unavailable_view(self):
        for p in (dict(pair(),min_px=2000),dict(pair(),points=[[0,0,0],[0,0,0]]),
                  dict(pair(),points=[[12,16,14],[-9,-8,-16]]),dict(pair(),ids=['gate','fake'])):
            with self.assertRaises(Need):plan(staging={'pair':p})

    def test_locks(self):
        with self.assertRaises(Need):plan(control='manual',move='Profile',staging={'pair':pair()})
        with self.assertRaises(Need):plan(control='manual',move='Wide',staging={'locks':{'move':'TopDown'}})
        with self.assertRaises(Need):plan(control='manual',move='TopDown',staging={'locks':{'start':{'pitch':0}}})
        c=plan(control='manual',move='TopDown',staging={'locks':{'start':{'pitch':90},'end':{'pitch':90}}})
        self.assertEqual(c['owner'],'user')

    def test_hold_through_window(self):
        data=dict(control='manual',move='PushInHold',event_frame=40,staging={'hold':True})
        with self.assertRaises(Need):plan(**data)
        c=plan(critical_frames=[34,48],**data)
        self.assertEqual(c['move'],'PushInHold')
        with self.assertRaises(Need):plan(critical_frames=[34,40],**data)

    def test_lens_and_focus(self):
        for move in ('RackFocus','ZoomIn','Roll'):
            with self.assertRaises(Need):plan(control='manual',move=move,staging={'hold':True})

    def test_motion_requires_gain(self):
        self.assertEqual(plan(intent='scale')['move'],'Static')
        self.assertEqual(plan(intent='scale',staging={'motion_gain':'Показать, как прорезь связана с рамой'})['move'],'PushInHold')
        with self.assertRaises(Need):plan(move='Orbit',staging={'light':'Ровный свет'})
        self.assertEqual(plan(move='Orbit',control='manual',staging={'light':'Ровный свет'})['move'],'Orbit')

    def test_actual_path(self):
        c=plan(intent='path')
        self.assertEqual(c['move'],'Wide')
        c=plan(intent='path',params={'path':[[0,0,0],[1,1,1]]},staging={'motion_gain':'Сохранить идентичность метки'})
        self.assertEqual(c['move'],'Follow')
        self.assertEqual(c['camera'][-1]['target'],[1,1,1])

    def test_bridge(self):
        b=brief()
        b['shots'].append(copy.deepcopy(b['shots'][0]))
        b['shots'][1]['id']='B'
        cp=b['shots'][1]['camera_plan']
        cp['staging']={'bridge':'guide'}
        prepare(b)
        b['shots'][0]['camera_plan']['anchors']=['gate']
        with self.assertRaises(Need):prepare(b)

    def test_optional_reason_does_not_invalidate_pixels(self):
        self.assertEqual(pixels(prepare(brief())[0]),pixels(prepare(brief(reason='Прямо виден просвет'))[0]))

    def test_legacy_path(self):
        c=plan(intent='path',params={'path':[[0,0,0],[1,1,1]]})
        self.assertEqual(c['move'],'Follow')

    def test_bad_geometry(self):
        for p in (dict(pair(),width=0),dict(pair(),margin=.9),dict(pair(),min_px=float('nan')),
                  dict(pair(),points=[[0,0,math.inf],[0,0,0]])):
            with self.assertRaises(Need):plan(staging={'pair':p})

    def test_duplicate_reveal(self):
        b=brief(intent='scale',staging={'motion_gain':'Сопоставить крупный и общий виды'})
        b['shots'].append(copy.deepcopy(b['shots'][0]))
        b['shots'][1]['id']='B'
        with self.assertRaises(Need):prepare(b)
        b['shots'][1]['camera_plan']['evidence']='Выход из паза'
        prepare(b)

    def test_still(self):
        b=brief(intent='scale',region=[0,0,.4,.4],reading_order=['gate','guide'],staging={'motion_gain':'Соединить виды'})
        b['output']='still'
        self.assertEqual(prepare(b)[0]['camera_plan']['move'],'Static')

    def test_no_phantom_scene(self):
        b=brief()
        b['cinematography'].pop('base')
        with self.assertRaises(Need):prepare(b)

    def test_manual_custom(self):
        c=plan(control='manual',camera=[dict(target=[0,0,0],pitch=90,yaw=0,span=1,fov=38,p=p) for p in [0,1]],staging={'pair':pair()})
        self.assertEqual(c['move'],'Custom')
        self.assertTrue(c['coverage']['event_estimate']['fit'])

if __name__=='__main__':unittest.main()
