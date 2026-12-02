import csv,json,unittest
import run
class Check(unittest.TestCase):
    def test_gap_and_vintage(self):
        i=run.idx(2000,12);x={m:4 for m in range(i-14,i+1)}
        self.assertEqual(0,run.gap(x,i));x[i]=7
        self.assertEqual(1,run.gap(x,i));del x[i-1]
        self.assertIsNone(run.gap(x,i))
        self.assertEqual('2025-02',run.iso(run.vintage('RUC25Q1')))
    def test_emitted_timing(self):
        with (run.ROOT/'vintage_signals.csv').open() as f:
            rows=list(csv.DictReader(f))
        self.assertTrue(all(r['latest_observation']<r['origin'] for r in rows))
        self.assertEqual(len(rows),len({r['origin'] for r in rows}))
        self.assertEqual(sum(r['vintage_signal']!=r['revised_proxy_signal'] for r in rows),2)
    def test_confusion_output(self):
        j=json.loads((run.ROOT/'metrics.json').read_text());self.assertEqual(j['origins'],223)
        self.assertEqual([j['nowcast_vintage'][k] for k in ['tp','fp','tn','fn']],[19,34,160,10])
