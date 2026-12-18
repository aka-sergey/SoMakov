"""Offline checks for the optional pre-production diagram. Synthetic inputs only."""
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_42 import case, route


def brief(request='draft'):
    b = case(request)
    b.pop('workflow', None)
    return b


def reply(b, choice, old=None, **data):
    decision = dict(request_id=b['intake']['request_id'], choice=choice, **data)
    return route(dict(b, workflow=decision), old)


class TestWorkflow44(unittest.TestCase):
    def closed(self, state, expected):
        self.assertEqual(state['state'], expected)
        self.assertFalse(state['production_allowed'])
        self.assertEqual(state['frame_count'], 0)
        self.assertEqual(state['load'], [])
        self.assertEqual(state['external_calls'], 0)
        self.assertNotIn('timeline', state)

    def test_silence_never_starts_work(self):
        b = brief()
        offer = route(b)
        self.closed(offer, 'offer')
        self.assertTrue(offer['questions'])
        self.assertEqual(len(offer['options']), 2)
        self.assertNotIn('diagram', offer)
        self.closed(route(b, offer), 'offer')

    def test_skip_respects_interview_and_blender(self):
        b = brief()
        del b['intake']['blender']
        self.closed(reply(b, 'skip'), 'clarify')
        b['intake']['answered_for'] = 'yesterday'
        self.closed(reply(b, 'skip'), 'ask')

    def test_skip_has_no_second_confirmation(self):
        b = brief()
        result = reply(b, 'skip', route(b))
        self.assertEqual(result['state'], 'preview')
        self.assertTrue(result['production_allowed'])
        self.assertEqual(result['blender_status'], 'excluded')
        self.assertNotIn('diagram', result)

    def test_offer_precedes_internal_research(self):
        b = dict(brief(), goal='explain')
        offer = route(b)
        self.closed(offer, 'offer')
        self.closed(reply(b, 'show', offer), 'diagram')
        work = reply(b, 'skip', offer)
        self.assertEqual(work['state'], 'develop')
        self.assertFalse(work['production_allowed'])
        self.assertIn('mechanism-analyst', work['load'])

    def test_show_is_a_short_plan_only(self):
        b = brief()
        shown = reply(b, 'show', route(b))
        self.closed(shown, 'diagram')
        self.assertIn('flowchart TD', shown['diagram'])
        chart = shown['flowchart']
        self.assertEqual(chart['type'], 'flowchart')
        self.assertTrue(4 <= len(chart['nodes']) <= 6)
        self.assertTrue(chart['edges'])
        self.assertTrue(shown['diagram_hash'])

    def test_only_the_displayed_revision_can_start(self):
        b = brief()
        shown = reply(b, 'show')
        token = shown['diagram_hash']
        self.closed(reply(b, 'start', diagram_hash=token), 'offer')
        self.closed(reply(b, 'start', shown, diagram_hash='wrong'), 'diagram')
        result = reply(b, 'start', shown, diagram_hash=token)
        self.assertEqual(result['state'], 'preview')
        self.assertTrue(result['production_allowed'])

    def test_edit_before_start_keeps_the_same_interview(self):
        b = brief()
        first = reply(b, 'show')
        b['intake']['answers']['action'] = 'Повторить момент контакта крупно'
        second = reply(b, 'start', first, diagram_hash=first['diagram_hash'])
        self.closed(second, 'diagram')
        self.assertEqual(second['request_id'], first['request_id'])
        self.assertNotEqual(second['diagram_hash'], first['diagram_hash'])
        result = reply(b, 'start', second, diagram_hash=second['diagram_hash'])
        self.assertTrue(result['production_allowed'])

    def test_old_choice_is_not_a_new_answer(self):
        for choice in ('skip', 'show', 'start'):
            with self.subTest(choice=choice):
                b = brief('today')
                b['workflow'] = dict(request_id='yesterday', choice=choice)
                self.closed(route(b), 'offer')

    def test_plan_only_remains_plan_only(self):
        b = dict(brief(), output='plan')
        shown = reply(b, 'show')
        result = reply(b, 'start', shown, diagram_hash=shown['diagram_hash'])
        self.assertEqual(result['state'], 'plan')
        self.assertFalse(result['production_allowed'])
        self.assertEqual(result['frame_count'], 0)

    def test_previous_shots_survive_the_offer_and_diagram(self):
        previous = reply(brief('original'), 'skip')
        edit = brief('revision')
        edit['intake']['answers']['camera'] = 'B=/DollyOut'
        offer = route(edit, previous)
        self.closed(offer, 'offer')
        shown = reply(edit, 'show', offer)
        self.closed(shown, 'diagram')
        result = reply(edit, 'start', shown, diagram_hash=shown['diagram_hash'])
        self.assertEqual(result['refresh'], ['B'])
        self.assertTrue(result['reuse_geometry'])


    def test_completed_id_remains_closed_on_resubmission(self):
        b = brief()
        old = reply(b, 'skip')
        for _ in range(3):
            old = reply(b, 'skip', old)
            self.closed(old, 'ask')
        self.assertTrue(reply(brief('next'), 'skip', old)['production_allowed'])

    def test_internal_clarification_keeps_skip(self):
        b = dict(brief(), goal='explain')
        work = reply(b, 'skip')
        clarify = route(dict(b, critical_gaps=['Какой масштаб?']), work)
        self.closed(clarify, 'clarify')
        self.assertEqual(route(dict(b, critical_gaps=[]), clarify)['state'], 'develop')

    def test_changed_scope_needs_updated_diagram(self):
        b = dict(brief(), goal='explain')
        shown = reply(b, 'show')
        work = reply(b, 'start', shown, diagram_hash=shown['diagram_hash'])
        self.assertEqual(work['state'], 'develop')
        self.assertEqual(route(dict(b, facts=['model']), work)['state'], 'develop')
        b['intake']['blender'] = 'yes'
        updated = route(b, work)
        self.closed(updated, 'diagram')
        self.assertIn('Blender', updated['diagram'])
        self.assertNotEqual(updated['diagram_hash'], shown['diagram_hash'])

    def test_clarify_during_diagram_does_not_repeat_offer(self):
        b = brief()
        shown = reply(b, 'show')
        question = route(dict(b, critical_gaps=['Какой ракурс?']), shown)
        self.closed(question, 'clarify')
        self.closed(route(dict(b, critical_gaps=[]), question), 'diagram')

    def test_language_follows_interview(self):
        b = dict(brief(), discovery={'language': 'en-US'})
        self.assertIn('Show', route(b)['options'][0])
        self.assertIn('Build video', reply(b, 'show')['diagram'])

    def test_chat_labels_are_plain_and_short(self):
        b = brief()
        b['subject'] = '"] --> link[<script>%%{click} ' + 'X' * 100
        b['intake']['answers']['action'] = 'Сравнить два положения затвора, камера неподвижна'
        one = reply(b, 'show')
        self.assertNotIn('<', one['diagram'])
        self.assertNotIn('%%{', one['diagram'])
        self.assertEqual(one['diagram'].count('-->'), len(one['flowchart']['edges']))
        b['intake']['answers']['action'] += ', в замедлении'
        two = reply(b, 'show', one)
        self.assertNotEqual(one['diagram'], two['diagram'])
        for node in two['flowchart']['nodes']:
            self.assertLessEqual(len(node['label']), 47)

    def test_no_activity_before_choice(self):
        import activity
        import json
        import tempfile
        b = brief()
        preview = reply(b, 'skip')
        del preview['workflow']
        with tempfile.TemporaryDirectory() as root:
            data, log = Path(root) / 'state.json', Path(root) / 'log.jsonl'
            for state in [route(b), reply(b, 'show'), preview]:
                data.write_text(json.dumps(state), encoding='utf-8')
                with self.assertRaises(ValueError):
                    activity.run([str(data), str(log), 'packet'])
                self.assertFalse(log.exists())


if __name__ == '__main__':
    unittest.main()
