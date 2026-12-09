import csv
import tempfile
import unittest
from pathlib import Path
from hindiprag.data import read_json, write_json, sha
from hindiprag.pilot import top_set, pair_outcome, strict_pairs, components, summarize_predictions, run


def row(choice,tied=''):
    return {'preferred_candidate_id':choice,'tied_candidate_ids':tied}


class PilotTests(unittest.TestCase):
    def test_third_winner_does_not_order_unselected_pair(self):
        self.assertEqual(pair_outcome(row('C'),'A','B'),'unknown')
        self.assertEqual(pair_outcome(row('tie','A|B|C'),'A','B'),'tie')
        self.assertEqual(pair_outcome(row('tie','A|C'),'A','B'),'left')
        self.assertEqual(pair_outcome(row('none'),'A','B'),'unknown')
        self.assertEqual(strict_pairs([row('tie','A|B|C')]),[])
        self.assertEqual(strict_pairs([row('tie','A|C')]),[(0,1),(2,1)])
        self.assertEqual(strict_pairs([row('C')]),[(2,0),(2,1)])

    def test_transitive_leakage_groups(self):
        families={k:{'template_group_id':v} for k,v in [('a','g1'),('b','g1'),('c','g2'),('d','g3')]}
        c=components(families,[('b','c')])
        self.assertEqual(c['a'],c['c']); self.assertNotEqual(c['a'],c['d'])

    def test_all_ties_cannot_inflate_informative_metric(self):
        r=summarize_predictions([row('tie','A|B|C'),row('B')],['A','A'])
        self.assertEqual(r['all_resolved']['accuracy'],.5)
        self.assertEqual(r['informative']['accuracy'],0.)
        self.assertEqual(r['single_winner']['contexts'],1)

    def test_real_pilot_pipeline_preserves_data_and_holds_out_groups(self):
        pref=Path('pilot/varun/preferences.csv');ratings=Path('pilot/varun/candidate_ratings.csv')
        before=(sha(pref),sha(ratings),sha('data/splits.json'))
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);cfg=read_json('configs/pilot.json')
            cfg['features']={'ngram_range':[2,3],'max_features':100,'interaction_features':128}
            write_json(root/'config.json',cfg)
            # main appends blank expansion rows after the 288 real ratings.
            # Include an unknown family too: unanswered templates are not data.
            mixed=root/'mixed_ratings.csv'
            mixed.write_bytes(ratings.read_bytes())
            with Path('pilot/candidate_ratings_template.csv').open(newline='',encoding='utf-8') as file:
                reader=csv.DictReader(file);fields=reader.fieldnames;blank=next(reader)
            with mixed.open('a',newline='',encoding='utf-8') as file:
                writer=csv.DictWriter(file,fieldnames=fields)
                writer.writerow(dict(blank,family_id='F025'))
                writer.writerow(dict(blank,family_id='F300'))
            mixed_before=sha(mixed)
            result=run(pref,mixed,root/'out',root/'config.json')
            self.assertEqual(sha(mixed),mixed_before)

            report=read_json(root/'out/results.json')
            self.assertEqual(result['families'],24)
            self.assertEqual(report['context_count'],96)
            self.assertEqual(report['reviewer_count'],1)
            self.assertIsNone(report['inter_rater_agreement'])
            test_ids=[]
            for fold in report['folds']:
                self.assertFalse(set(fold['train_family_ids']) & set(fold['heldout_family_ids']))
                test_ids.extend(fold['heldout_family_ids'])
            self.assertEqual(len(test_ids),24);self.assertEqual(len(set(test_ids)),24)
            self.assertEqual(report['models']['B2_grouped_oof']['informative']['contexts'],36)
            self.assertFalse((root/'out/manifest.json').exists()) # No fake frozen release.
        self.assertEqual(before,(sha(pref),sha(ratings),sha('data/splits.json')))

    def test_partially_answered_rating_without_reviewer_still_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);mixed=root/'ratings.csv'
            mixed.write_bytes(Path('pilot/varun/candidate_ratings.csv').read_bytes())
            with Path('pilot/candidate_ratings_template.csv').open(newline='',encoding='utf-8') as file:
                reader=csv.DictReader(file);fields=reader.fieldnames;blank=next(reader)
            with mixed.open('a',newline='',encoding='utf-8') as file:
                writer=csv.DictWriter(file,fieldnames=fields)
                writer.writerow(dict(blank,meaning_fidelity='pass'))
            with self.assertRaisesRegex(ValueError,'annotator_id is required'):
                run(Path('pilot/varun/preferences.csv'),mixed,root/'out')
            self.assertFalse((root/'out').exists())
