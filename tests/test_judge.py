import json
import tempfile
import unittest
from pathlib import Path
from hindiprag.data import read_json, jsonl, write_json
from hindiprag.judge import make_request, parse_answer, execute, expand, pilot


class JudgeTests(unittest.TestCase):
    def test_blinding_and_order_swap(self):
        f=jsonl('data/draft/families.jsonl')[0];cfg=read_json('configs/judge.json')
        request,aliases=make_request(f,'familiar','scenario',cfg)
        second,swapped=make_request(f,'familiar','scenario',cfg,True)
        self.assertEqual(list(aliases.values()),list(reversed(list(swapped.values()))))
        shown=json.loads(request['messages'][1]['content'])
        self.assertEqual(set(shown),{'relationship','scenario','responses'})
        self.assertEqual({r['id'] for r in shown['responses']},{'X1','X2','X3'})
        self.assertNotIn('preferred_candidate_id',json.dumps(request))
        self.assertNotIn('register_label',json.dumps(request))

    def test_preserve_ties_and_reject_invalid_outputs(self):
        aliases={'X1':'C','X2':'A','X3':'B'}
        good=json.dumps({'decision':'preference','preferred':['X1','X3'],'rationale':'Equivalent.'})
        self.assertEqual(parse_answer(good,aliases)['preferred'],['B','C'])
        for preferred,decision in [([], 'preference'),(['A'],'preference'),(['X1','X1'],'preference'),(['X1'],'none')]:
            with self.assertRaises(ValueError):
                parse_answer(json.dumps(dict(decision=decision,preferred=preferred,rationale='x')),aliases)

    def test_resume_without_rejudging_and_fail_closed(self):
        f=jsonl('data/draft/families.jsonl')[0];cfg=read_json('configs/judge.json');calls=[]
        def fake(payload,config):
            calls.append(payload)
            text=json.dumps(dict(decision='preference',preferred=['X1','X2','X3'],rationale='Test only'))
            return {'choices':[{'message':{'content':text},'finish_reason':'stop'}]},text
        with tempfile.TemporaryDirectory() as d:
            items=[(f['family_id'],'familiar','scenario',False)]
            a=execute(items,{f['family_id']:f},cfg,d,fake)
            b=execute(items,{f['family_id']:f},cfg,d,fake)
            self.assertEqual(a,b);self.assertEqual(len(calls),1)
            path=next(Path(d).glob('*.json'));r=read_json(path);r['judgment']['preferred']=['A'];write_json(path,r)
            with self.assertRaises(ValueError):execute(items,{f['family_id']:f},cfg,d,fake)

    def test_all_tie_fake_judge_cannot_pass_screening(self):
        def fake(payload,config):
            text=json.dumps(dict(decision='preference',preferred=['X1','X2','X3'],rationale='Synthetic fixture'))
            return {'choices':[{'message':{'content':text},'finish_reason':'stop'}]},text
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'pilot'
            result=pilot('configs/judge.json',out,backend=fake)
            self.assertEqual(result['status'],'PILOT_FAILED')
            self.assertEqual(result['metrics']['informative_exact_agreement']['rate'],0.)
            self.assertEqual(result['metrics']['order_consistency']['rate'],1.)
            with self.assertRaisesRegex(ValueError,'failed pilot'):expand(out,Path(d)/'expanded')
            self.assertFalse((Path(d)/'expanded').exists())
