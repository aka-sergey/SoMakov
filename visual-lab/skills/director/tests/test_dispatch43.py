"""Synthetic-only tests. A role loaded from disk never counts as a completed result."""
import json,sys,tempfile,unittest
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from test_mechanism43 import lesson,route,cp
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'visual-qa/scripts'))
import activity,inspect_explanation as qa

class TestDispatch43(unittest.TestCase):
    def setUp(self):
        scratch=tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root=Path(scratch.name)
        self.state=self.root/'state.json'
        self.log=self.root/'steps.jsonl'
        self.b=lesson()
        self.plan=route(self.b)
        self.save(self.plan)
    def save(self,d):self.state.write_text(json.dumps(d),encoding='utf-8')
    def task(self,*args):return activity.run([str(self.state),str(self.log),*args])
    def test_packets_do_not_complete_work(self):
        for name in self.plan['load']:
            p=self.task('packet',name)
            self.assertEqual(p['status'],'loaded_only')
            self.assertIn('name: '+name,p['instructions'])
            self.assertEqual(p['evidence'][0]['shot'],'B')
        self.assertFalse(self.log.exists())
        self.assertEqual(self.task('report')['planned_without_result'],self.plan['load'])
    def test_premature_and_unknown_roles(self):
        for k in ['studio-3d','factory','../bad']:
            with self.assertRaises(ValueError):self.task('packet',k)
        b=self.b;del b['intake']
        self.save(route(b))
        with self.assertRaises(ValueError):self.task('packet')
    def test_automatic_obstruction_goes_to_crew(self):
        cp(self.b).update(control='auto',required_visible=False)
        plan=route(self.b)
        self.assertEqual((plan['state'],plan['questions']),('develop',[]))
        self.assertNotIn('timeline',plan)
        self.assertIn('cinematographer',plan['load'])
    def test_altered_model_label(self):
        self.b['model_label']='Несогласованная подпись'
        self.assertEqual(route(self.b)['state'],'develop')
    def test_log_invalidates_failed_and_changed_work(self):
        self.task('enter','researcher','check')
        self.task('done','reviewed','--note','artificial fixture, no real data')
        self.assertEqual(self.task('next')['module'],'mechanism-analyst')
        self.task('enter','researcher','recheck')
        self.task('failed','evidence missing')
        self.assertEqual(self.task('next')['module'],'researcher')
        self.task('enter','researcher','check')
        self.task('done','reviewed','--note','test only')
        self.b['mechanism']['test']='Новое сравнение двух положений в условной модели'
        self.save(route(self.b))
        self.assertEqual(self.task('next')['module'],'researcher')
        self.assertIn('researcher',self.task('report')['stale_revisions'])
    def test_fake_review_is_not_success(self):
        f=self.root/'file.mp4';f.write_bytes(b'fake')
        self.assertEqual(qa.review(self.plan,f,'video')['status'],'needs_review')
        with self.assertRaises(ValueError):qa.review(self.plan,f,'video',observations={'artifact_sha256':'invalid'})
        with self.assertRaises(ValueError):qa.review(self.plan,f,'html')
        observed=dict(artifact_sha256=qa.sha(f),review_hash=self.plan['review_hash'],links={'open':{'contradiction':True}})
        self.assertEqual(qa.review(self.plan,f,'video',observations=observed)['status'],'rework')
    def test_scene_change_independent_of_camera(self):
        self.assertEqual(qa.changes([([0,2,1],[0,1,1]),([0,8,1],[0,7,1])]),0)
        self.assertGreater(qa.changes([([0,2,1],[0,1,1]),([0,8,1],[0,2,1])]),0)
if __name__=='__main__':unittest.main()
