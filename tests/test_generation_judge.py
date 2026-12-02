import json
import tempfile
import unittest
from pathlib import Path
from hindiprag.data import write_json
from hindiprag.generation_judge import parse, run


class GenerationJudgeTests(unittest.TestCase):
    def test_reject_bad_scores_and_duplicates(self):
        row=dict(id='X1',appropriateness=3,fidelity=3,naturalness=3,rationale='fixture')
        with self.assertRaises(ValueError):parse(json.dumps({'ratings':[row,row]}),{'X1':'text'})
        row['fidelity']=True
        with self.assertRaises(ValueError):parse(json.dumps({'ratings':[row]}),{'X1':'text'})

    def test_duplicate_outputs_share_ratings_and_cache(self):
        calls=[]
        def fake(payload,cfg):
            user=json.loads(payload['messages'][1]['content']);calls.append(user)
            text=json.dumps({'ratings':[dict(id=r['id'],appropriateness=3,fidelity=2,naturalness=4,rationale='Fixture only') for r in user['responses']]})
            return {'choices':[{'message':{'content':text},'finish_reason':'stop'}]},text
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);source=root/'selections';source.mkdir()
            write_json(source/'selections.json',[dict(family_id=f,audience=a,system=s,response='same',context='fixture',relationship='friend')
                for f in ('F001','F002') for a in ('familiar','respectful') for s in ('B0','M1','M2')])
            first=run(source,root/'ratings',backend=fake)
            second=run(source,root/'ratings',backend=fake)
            self.assertEqual(first,second);self.assertEqual(len(calls),4)
            self.assertTrue(all(len(c['responses'])==1 for c in calls))
            self.assertEqual(first['paired']['M2-B0']['fidelity']['ci95'],[0.,0.])
            self.assertEqual(first['label_source'],'model_rating')
