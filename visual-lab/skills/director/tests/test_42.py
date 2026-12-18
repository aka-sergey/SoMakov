"""Offline regression fixtures only. No project, consent, renderer or cost is involved."""
import copy,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'director/scripts'))
sys.path.insert(0,str(ROOT/'screenwriter/scripts'))
from direct import route
from timing import timeline

def case(r='test1'):
    a=dict(purpose='Показать порядок срабатывания',audience='Начинающий',scope='Условная модель',output='9:16',
           look='Светлая студия',camera='Камера на тебе',action='Сравнить до и после',sources='Схема',
           labels='Показать метку',audio='Без звука',limits='Только локально',success='Видны оба края')
    shots=[]
    for i in 'ABC':
        shots.append(dict(id=i,visual='Расстояние между контактами',seconds=2,
                  camera_plan=dict(question='Когда виден зазор?',evidence='Светлая полоса у края',
                     misread='Край просто вышел из резкости',anchors=['edge','stop'],event_offset=1,
                     fallback='Сместить камеру выше',move='Static',intent='contact')))
    return dict(workflow=dict(request_id=r,choice='skip'),subject='Контакт',goal='motion',output='video',stage='preview',fps=24,seconds=6,
        format='9:16',shots=shots,intake=dict(request_id=r,asked_for=r,answered_for=r,blender='no',
        response='Учебная модель. Без звука. Камера на тебе. Blender нет.',answers=a),
        cinematography=dict(control='auto',base=dict(target=[0,0,.2],pitch=7,yaw=13,span=1,fov=38)))

def cp(b,i=1):return b['shots'][i]['camera_plan']
class Test42(unittest.TestCase):
    def closed(self,d,expected='clarify'):
        self.assertEqual(d['state'],expected)
        self.assertEqual(d['frame_count'],0)
        self.assertFalse(d['production_allowed'])
        self.assertNotIn('timeline',d)
        self.assertFalse(d['load'])
    def test_form(self):
        b=case();del b['intake']
        d=route(b);self.closed(d,'ask')
        self.assertEqual(len(d['questionnaire']),13)
        self.assertEqual(d['questionnaire'][-1]['id'],'blender')
        self.assertEqual([x['id'] for x in d['scene_menu']],list('ABC'))
        self.assertTrue(all(x['free_entry'] and x['delegate'] and len(x['choices'])>=2 for x in d['scene_menu']))
    def test_current(self):
        b=case();b['intake']['answered_for']='stale';self.closed(route(b),'ask')
        b=case();b['intake']['response']=' ';self.closed(route(b),'ask')
        b=case();self.closed(route(b,route(b)),'ask')
    def test_placeholders(self):
        b=case()
        for k in b['intake']['answers']:b['intake']['answers'][k]='?'
        self.closed(route(b))
    def test_novice(self):
        b=case();b['intake'].update(response='Для новичка',answers=dict(audience='Для новичка'))
        d=route(b);self.closed(d)
        self.assertEqual(len(d['questions']),1)
        self.assertIn('путь',d['questions'][0])
        b=case();del b['intake']['answers']['audience']
        self.assertTrue(route(b,d)['production_allowed'])
    def test_meaning_before_missing(self):
        b=case();del b['intake']['answers']['camera']
        b['critical_gaps']=['Видим путь или измеряем давление?']
        d=route(b);self.closed(d);self.assertEqual(d['questions'],b['critical_gaps'])
        self.assertIn('camera',d['missing'])
        b=case();b['critical_gaps']=['Что означает цвет?'];self.closed(route(b))
    def test_tool_independent(self):
        b=case();d=route(b)
        self.assertEqual(d['blender_status'],'excluded')
        self.assertNotIn('studio-3d',d['load'])
        self.assertEqual(d['external_calls'],0)
        del b['intake']['blender'];d=route(b);self.closed(d)
        self.assertEqual(d['missing'],['blender'])
        b['intake']['blender']='yes'
        self.assertEqual(route(b)['blender_status'],'required')
        b['output']='plan';d=route(b)
        self.assertEqual(d['state'],'plan');self.assertFalse(d['production_allowed'])
    def test_semantics(self):
        b=case();b.update(cause_status='unknown',claims_cause=True);self.closed(route(b))
        b['claims_cause']=False;self.assertTrue(route(b)['production_allowed'])
        b.update(cause_status='illustrative');self.closed(route(b))
        b.update(model_label='Условная модель');self.assertTrue(route(b)['production_allowed'])
    def test_evidence(self):
        for goal,evidence,mod in [('science','map','graphics'),('motion','articulation','anima'),
               ('process','apparatus','machine'),('process','ui','seecode')]:
            b=case();b.update(goal=goal,evidence_kind=evidence)
            self.assertEqual(route(b)['content_module'],mod)
    def test_joint(self):
        b=case();cp(b).update(control='joint',alternatives=[
          dict(move='Profile',gain='Виден зазор',loss='Скрыт маршрут'),
          dict(move='TopDown',gain='Виден путь',loss='Скрыта высота')])
        self.closed(route(b))
        cp(b)['choice']='B';d=route(b)
        self.assertEqual(d['operator'][1]['move'],'TopDown')
        self.assertEqual(cp(d['timeline'])['camera'][0]['pitch'],90)
    def test_mixed(self):
        b=case();b['intake']['answers']['camera']='A=/DollyIn; B=05; C=auto'
        d=route(b)
        self.assertEqual([s['move'] for s in d['operator']],['DollyIn','Profile','Profile'])
        self.assertEqual([s['control'] for s in d['operator']],['manual','manual','auto'])
        b['intake']['answers']['camera']='B=999';self.closed(route(b))
    def test_mode_buttons(self):
        for phrase in ('Выбираем вместе','Задаю сам по сценам','Часть сцен задам сам'):
            b=case();b['intake']['answers']['camera']=phrase
            self.closed(route(b))
    def test_reorder(self):
        b=case();b['cinematography']['scene_order']=['C','A'];b['seconds']=4
        d=route(b);self.assertEqual([s['id'] for s in d['operator']],['C','A'])
        self.assertEqual(d['frame_count'],96)
        b['cinematography']['scene_order']=['Z'];self.closed(route(b))
    def test_conflict(self):
        b=case();cp(b).update(control='manual',move='Orbit',conflict='Кожух закрывает зазор.',required_visible=False)
        d=route(b);self.closed(d);self.assertIn('повтор',d['questions'][0])
        cp(b).update(resolution='Сохранить облёт. Согласован повтор в C.')
        self.assertEqual(route(b)['operator'][1]['move'],'Orbit')
    def test_memory(self):
        prev=route(case());b=case('t2')
        cp(b)['question']='Когда щель открывается?'
        self.assertFalse(route(b,prev)['reassemble'])
        b['intake']['answers']['camera']='Посмотри отсюда'
        self.closed(route(b,prev))
        b['camera_equivalence']='Подтверждена исходная точка B.'
        self.assertFalse(route(b,prev)['reassemble'])
    def test_invalidate(self):
        prev=route(case());b=case('t2')
        b['intake']['answers']['camera']='B=/DollyOut'
        self.assertEqual(route(b,prev)['refresh'],['B'])
        b=case()
        for i in [1,2]:cp(b,i)['transition_in']='continue'
        old=route(b)
        b['intake'].update(request_id='new',asked_for='new',answered_for='new')
        b['workflow']['request_id']='new'
        cp(b)['move']='Wide'
        self.assertEqual(route(b,old)['refresh'],list('ABC'))
    def test_retime(self):
        b=case();d=route(b)
        self.assertEqual(cp(d['timeline'])['event_frame'],72)
        b['shots'][0]['seconds']=3;b['seconds']=7
        plan=route(b)['timeline'];self.assertEqual(cp(plan)['event_frame'],96)
        self.assertEqual(timeline(plan)[1]['first'],72)
        cp(plan)['interval_frames']=[48,96]
        with self.assertRaises(ValueError):timeline(plan)
    def test_flow_or_pressure(self):
        b=case();b['subject']='Насос';b['evidence_kind']='apparatus'
        cp(b).update(question='Куда идёт топливо?',evidence='Метка проходит развилку',move='Follow',
                     params={'path':[[0,0,0],[.1,0,0]]},test='Какой узел следующий?')
        path=cp(route(b)['timeline'])
        cp(b).update(question='Когда растёт давление?',evidence='Изменение показания прибора',move='Static',
                     params={},test='Где видно изменение давления?')
        pressure=cp(route(b)['timeline'])
        for key in ['test','evidence','camera']:self.assertNotEqual(path[key],pressure[key])
    def test_unfamiliar_still(self):
        b=case();b.update(subject='Пропуски в нотной записи',output='still',goal='technical',shots=b['shots'][:1])
        x=cp(b,0);x.update(question='Почему здесь тишина?',misread='Исполнитель пропустил ноту',
            evidence='Вместо ноты есть знак паузы',anchors=['rest','beat'],test='Покажи знак паузы.')
        self.closed(route(b))
        x.update(region=[.2,.3,.6,.7],reading_order=['beat','rest'])
        d=route(b);self.assertEqual(d['frame_count'],1)
        self.assertNotIn('interval_frames',cp(d['timeline'],0))
        self.assertEqual(d['operator'][0]['move'],'Static')
if __name__=='__main__':unittest.main()
