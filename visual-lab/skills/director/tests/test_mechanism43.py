"""Offline director and explanation regressions. All sources and shots are synthetic."""
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_42 import case, cp, route


def lesson(request='fixture1'):
    b = case(request)
    link = dict(id='open', before='Край прижат к упору', interaction='Ползун отводит край',
                after='Между краем и упором зазор', scale='Вид сбоку',
                cue='Светлая полоса растёт', discriminator='Расстояние между метками растёт',
                source='rule', shot='B', actors=['edge', 'stop'], show='relative_motion',
                binding='edge.x - stop.x', action='Потянуть ползун', reset='Вернуть в ноль')
    mechanism = dict(question='Почему появился зазор?', answer='Ползун отводит контакт от упора',
                     scope='Идеальная жёсткая связь', alternative='Изменился угол обзора',
                     test='Проследить расстояние между метками при неподвижной камере',
                     basis='model', label='Учебная модель',
                     sources={'rule': dict(ref='Схема учебной модели, рис. 1',
                                           supports='Связь ползуна с контактом', status='model')},
                     contrast=dict(change='Зафиксировать ползун', prediction='Зазор не появится'),
                     links=[link])
    b.update(goal='explain', intent_type='mechanism', evidence_kind='apparatus', mechanism=mechanism)
    b['intake']['answers']['purpose'] = mechanism['question']
    return b


class TestMechanism43(unittest.TestCase):
    def blocked(self, plan, state='develop'):
        self.assertEqual(plan['state'], state)
        self.assertFalse(plan['production_allowed'])
        self.assertEqual(plan['frame_count'], 0)
        self.assertEqual(plan['external_calls'], 0)
        self.assertNotIn('timeline', plan)
        if state == 'develop':
            self.assertTrue(plan['internal_work'])
            self.assertFalse(plan['questions'])
        elif state == 'clarify':
            self.assertTrue(plan['questions'])

    def preview(self, b, old=None):
        p = route(b, old)
        self.assertEqual(p['state'], 'preview', p.get('internal_work', p.get('questions')))
        self.assertTrue(p['production_allowed'])
        self.assertEqual(p['external_calls'], 0)
        return p

    def test_plan_is_not_proof(self):
        p = self.preview(lesson())
        self.assertEqual(p['visual_proof'], 'pending')
        self.assertEqual(p['execution_log'], [])
        order = ['researcher', 'mechanism-analyst', 'screenwriter', 'cinematographer', 'visual-qa']
        indices = [p['planned_modules'].index(k) for k in order]
        self.assertEqual(indices, sorted(indices))
        witness, = p['witnesses']
        self.assertEqual(witness['shot'], 'B')
        self.assertEqual(witness['event_frame'], cp(p['timeline'])['event_frame'])

    def test_fresh_request_cannot_recycle_stale_explanation(self):
        old = self.preview(lesson())
        for field, value in [('purpose', 'Почему стержень изгибается?'),
                             ('action', 'Сравнить изгиб двух стержней'),
                             ('success', 'Видна деформация стержня')]:
            with self.subTest(field=field):
                b = lesson('fixture2')
                b['intake']['answers'][field] = value
                self.blocked(route(b, old))
        b = lesson('fixture3')
        b['intake']['answers']['purpose'] = 'Отчего возник зазор?'
        b['intent_equivalence'] = 'Тот же вопрос о зазоре, те же две метки и положение ползуна.'
        self.preview(b, old)

    def test_explicit_and_implicit_why_cannot_hide_behind_observe(self):
        for goal, purpose in [('explain', 'Показать движение'),
                              ('process', 'Каким образом появляется зазор?'),
                              ('motion', 'За счёт чего отходит край?')]:
            with self.subTest(goal=goal):
                b = case()
                b.update(goal=goal, intent_type='observe')
                b['intake']['answers']['purpose'] = purpose
                self.blocked(route(b))
        b = case()
        b.update(intent_type='observe', scope_note='Только последовательность, без вывода о причине.')
        b['intake']['answers']['purpose'] = 'Сравнить два положения контакта'
        self.assertNotIn('witnesses', self.preview(b))

    def test_unrelated_followup_does_not_clear_user_gap(self):
        b = lesson()
        question = 'Какой именно механизм показываем?'
        b['critical_gaps'] = [question]
        pending = route(b)
        self.blocked(pending, 'clarify')
        del b['critical_gaps']
        b['intake']['response'] = 'Аудитория школьники'
        still_pending = route(b, pending)
        self.blocked(still_pending, 'clarify')
        self.assertIn(question, still_pending['questions'])
        b['intake']['response'] = 'Ползун с жёсткой связью'
        b['critical_gaps'] = []
        self.preview(b, still_pending)

    def test_camera_is_not_the_interaction(self):
        for change in [dict(show='DollyIn'), dict(show='state_change', binding=' '),
                       dict(show='state_change', binding='/Zoom', before='Камера далеко',
                            interaction='Камера подъезжает', after='Контакт крупно',
                            cue='Изображение стало больше')]:
            with self.subTest(change=change):
                b = lesson()
                b['mechanism']['links'][0].update(change)
                self.blocked(route(b))

    def test_sources_must_cover_the_claim(self):
        for status, ref in [('model', 'Схема'), ('hypothesis', 'Версия'), ('checked', ' '),
                            ('checked', 'TBD'), ('pending', 'Схема')]:
            with self.subTest(status=status, ref=ref):
                b = lesson()
                b['mechanism']['basis'] = 'sourced'
                b['mechanism']['sources']['rule'].update(status=status, ref=ref)
                self.blocked(route(b))
        b = lesson()
        b['mechanism']['basis'] = 'sourced'
        b['mechanism']['sources']['rule']['status'] = 'checked'
        self.preview(b)
        b['mechanism']['links'][0]['source'] = 'missing'
        self.blocked(route(b))

    def test_model_and_uncertainty(self):
        b = lesson()
        b['mechanism']['label'] = ' '
        self.blocked(route(b))
        b = lesson()
        b['cause_status'] = 'illustrative'
        self.preview(b)
        b.update(cause_status='unknown', claims_cause=True)
        self.blocked(route(b), 'clarify')
        b['claims_cause'] = False
        self.blocked(route(b))
        b['mechanism'].update(basis='hypothesis', label='Гипотеза')
        self.preview(b)

    def test_missing_visible_difference_or_scene(self):
        for change in [dict(discriminator=' '), dict(shot='deleted'), dict(actors=[]),
                       dict(actors=['edge']), dict(actors=['edge', 'ghost']),
                       dict(scale_change=True), dict(time_change=True),
                       dict(after='Край прижат к упору')]:
            with self.subTest(change=change):
                b = lesson()
                b['mechanism']['links'][0].update(change)
                self.blocked(route(b))
        b = lesson()
        cp(b).update(control='manual', move='Orbit', required_visible=False)
        self.blocked(route(b), 'clarify')

    def test_prediction_is_not_a_demonstrated_comparison(self):
        for change in [dict(prediction=' '), dict(change=' '), dict(shown=True)]:
            with self.subTest(change=change):
                b = lesson()
                b['mechanism']['contrast'].update(change)
                self.blocked(route(b))

    def test_interactive_requires_action_and_reset(self):
        b = lesson()
        b['output'] = 'html'
        self.preview(b)
        for key in ['action', 'reset']:
            with self.subTest(key=key):
                b = lesson()
                b['output'] = 'html'
                del b['mechanism']['links'][0][key]
                self.blocked(route(b))

    def test_evidence_selects_specialists(self):
        for kind, expected in [('wildlife', {'anima', 'motion-lab'}),
                               ('orbit', {'motion-lab', 'graphics'}),
                               ('ui', {'seecode'}), ('apparatus', {'machine'})]:
            with self.subTest(kind=kind):
                b = lesson()
                b['evidence_kind'] = kind
                self.assertTrue(expected.issubset(self.preview(b)['planned_modules']))

    def test_minor_edit_needs_new_interview_but_no_new_mechanism(self):
        b = case()
        b['intent_type'] = 'edit'
        old = self.preview(b)
        self.blocked(route(b, old), 'ask')
        b = case('test2')
        b['intent_type'] = 'edit'
        b['intake']['answers']['labels'] = 'Подпись «Край»'
        b['overlays'] = ['Край']
        p = self.preview(b, old)
        self.assertNotIn('mechanism-analyst', p['planned_modules'])
        self.assertTrue(p['reassemble'])


if __name__ == '__main__':
    unittest.main()
