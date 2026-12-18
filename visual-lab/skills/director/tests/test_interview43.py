"""Synthetic fixtures only. No user consent, providers or media required."""
import copy
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from interview import tailor, followups


def form():
    keys = ('purpose audience scope output look camera action sources labels '
            'audio limits success blender').split()
    return [dict(id=k, title='test') for k in keys]


def options():
    return dict(subject='Появление узора', discovery=dict(
        goals=[dict(label='Рассмотреть', visible='смотрим на деталь'),
               dict(label='Сравнить', visible='в двух видах сохраняем масштаб')],
        scenes=[dict(name='Исходное положение',views=['Профиль','План сверху']),
                dict(name='2. Переход',views=['Остановиться','Повторить крупнее'])],
        proposals=dict(look='Без стилизации',blender='Да'),
        blender_use='Можно сделать схему.'))


def fork(topic='scope'):
    return dict(topic=topic, question='Какой объём показываем?',
                options=['Один пример с повтором','Два примера в сравнении'])


class TestInterview43(unittest.TestCase):
    def test_shape_and_no_side_effects(self):
        inp = form()
        b = options()
        old = copy.deepcopy(b)
        out = tailor(b, inp)
        self.assertEqual(len(out), 13)
        self.assertEqual([x['id'] for x in out], [x['id'] for x in inp])
        self.assertEqual(b, old)
        self.assertEqual(inp, form())
        self.assertEqual(len(out[5]['options']),4)
        self.assertEqual(out[-1]['options'], ['Да','Нет','Реши сам'])
        self.assertNotIn('Предлагаю',out[-1]['title'])
        self.assertIn('схему', out[-1]['title'])
        self.assertNotIn('2. 2.', out[5]['title'])
        self.assertIn('План сверху', out[5]['title'])
        self.assertIn('Оператору', out[5]['title'])
        self.assertIn('Без стилизации',out[4]['title'])

    def test_unknown_topic_and_untrusted_defaults(self):
        b = {'subject':'Незнакомая система', 'intake':{'answers':{'look':'old response'}}}
        out = tailor(b, form())
        self.assertIn('Незнакомая система',out[0]['title'])
        self.assertNotIn('old response',str(out))
        self.assertEqual(len(out[0]['options']),4)
        self.assertEqual(followups(b), [])

    def test_useful_variants(self):
        b = options()
        out = tailor(b, form())
        self.assertIn('деталь',out[0]['options'][0])
        self.assertIn('масштаб',out[0]['options'][1])
        self.assertEqual(followups(b), [])
        b['discovery']['goal_open'] = True
        b['discovery']['forks'] = [fork('purpose'),fork('scope')]
        q = followups(b)
        self.assertEqual(len(q),2)
        self.assertIn('масштаб',q[0])
        self.assertIn('пример',q[1])

    def test_short_followups_and_resolution(self):
        b = options()
        d = b['discovery']
        d['forks'] = [dict(fork(),question='Объём %d?' % n) for n in range(4)]
        self.assertEqual(len(followups(b)),3)
        d['forks'][0]['decision'] = 'Один пример'
        self.assertNotIn('Объём 0?',str(followups(b)))
        d['forks'][0]['decision'] = 'НЕ ЗНАЮ!'
        self.assertIn('Объём 0?',str(followups(b)))
        for f in d['forks']:
            f['decision']='Два примера'
        self.assertEqual(followups(b),[])

    def test_distinct_choices_only(self):
        for choices in [['Профиль',' профиль '], ['?','Профиль'], 'abc']:
            with self.assertRaises(ValueError):
                followups({'discovery':dict(forks=[dict(fork(),options=choices)])})
        with self.assertRaises(ValueError):
            followups({'discovery':dict(forks=[fork('blender')])})

    def test_planner_keeps_an_open_fork_until_answered(self):
        from direct import route
        b = options()
        b['discovery']['forks'] = [fork()]
        b['intake'] = dict(request_id='synthetic')
        ask = route(b)
        self.assertEqual(ask['state'], 'ask')
        self.assertIn('масштаб', ask['questionnaire'][0]['options'][1])
        b['intake'].update(asked_for='synthetic', answered_for='synthetic',
                            response='Для новичка', answers={'audience':'Для новичка'})
        unresolved = route(b, ask)
        self.assertEqual(unresolved['state'], 'clarify')
        self.assertFalse(unresolved['production_allowed'])
        self.assertEqual(len(unresolved['questions']), 1)
        self.assertIn('объём',unresolved['questions'][0])
        del b['discovery']
        b['intake']['answers'] = {'look':'Студийный свет'}
        b['intake']['response'] = 'Гладкий студийный свет'
        still = route(b, unresolved)
        self.assertEqual(still['questions'], unresolved['questions'])
        b['discovery'] = {'forks':[dict(fork(), decision='Один пример')]}
        b['intake']['response'] = 'Один пример'
        b['intake']['answers'] = {'scope':'Один пример'}
        current = route(b, still)
        self.assertNotEqual(current['questions'], unresolved['questions'])
        self.assertEqual(current['intake']['answers']['audience'], 'Для новичка')
        self.assertFalse(current['production_allowed'])

    def test_medium_changes_task(self):
        self.assertIn('Оставить без звука',tailor(dict(output='still'),form())[9]['title'])
        self.assertIn('вернуться',tailor(dict(output='html'),form())[6]['title'])
        self.assertIn('правка',tailor(dict(goal='edit'),form())[0]['options'][0])
        self.assertIn('viewers',tailor(dict(language='en-US'),form())[0]['title'])
        self.assertEqual(tailor(dict(language='en'),form())[-1]['options'],['Yes','No','You decide'])


if __name__ == '__main__':
    unittest.main()
