"""Deterministic fixtures test shared history, not quantum measurement."""
import ast
from pathlib import Path
import unittest
from experiment_history import add_run, record_message, record_batch, record_single, get_history, decision


def record(a=0,b=0,ab=0,bb=0):
    return dict(alice_bit=a,bob_bit=b,alice_basis=ab,bob_basis=bb)


class HistoryTests(unittest.TestCase):
    def test_message_matching_error_counts(self):
        state={}
        row=record_message(state,[record(1,0),record(1,1),record(0,1,0,1),record(0,0)],attack=100,mode='Random')
        self.assertEqual((row['sifted'],row['sample'],row['errors'],row['status']),(3,3,1,'SMALL_SAMPLE_HIGH'))
        self.assertAlmostEqual(row['qber'],100/3)
        self.assertIs(get_history(state)[0],row)

    def test_no_matching_bases(self):
        row=record_message({},[record(bb=1)],attack=100,mode='Random')
        self.assertIsNone(row['qber'])
        self.assertEqual(row['status'],'NO_ESTIMATE')

    def test_eve_setting_does_not_drive_detection(self):
        a=record_message({},[record(1,1)]*4,attack=100,mode='Random')
        b=record_message({},[record(1,1)]*4,attack=0,mode='Random')
        self.assertEqual(decision(a),decision(b))
        self.assertEqual(a['status'],'SMALL_SAMPLE_ZERO')

    def test_small_nonzero_below_threshold(self):
        row=record_message({},[record(0,1)]+[record()]*11,attack=100,mode='Random')
        self.assertEqual(row['status'],'SMALL_SAMPLE_ERRORS')

    def test_batch_and_message_share_history(self):
        state={}
        a=record_message(state,[record()],attack=0,mode='Random')
        b=record_batch(state,dict(total_qubits=2000,sifted_bits=1000,sample_size=500,error_bits=125,qber=25),source='BB84 batch',attack=100,noise=0)
        self.assertEqual([r['run'] for r in get_history(state)],[1,2])
        self.assertEqual((b['qber'],b['status']),(25,'REJECTED'))
        self.assertEqual(a['qber'],0)

    def test_threshold(self):
        for errors,status in [(54,'BELOW_THRESHOLD'),(55,'REJECTED')]:
            row=record_batch({},dict(total_qubits=2000,sifted_bits=1000,sample_size=500,error_bits=errors),source='BB84 batch',attack=0,noise=11)
            self.assertEqual(row['status'],status)

    def test_single_no_qber(self):
        row=record_single({},record(1,0),eve=True)
        self.assertIsNone(row['qber'])
        self.assertEqual((row['sifted'],row['sample']), (1,0))

    def test_invalid_counts(self):
        with self.assertRaises(ValueError):
            add_run({},source='x',method='x',attack=0,noise=0,qubits=4,sifted=2,sample=3,errors=0)

    def test_detection_analytics_do_not_simulate(self):
        tree=ast.parse(Path(__file__).with_name('dashboard.py').read_text())
        for fn in [n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('detection_page','analytics_page')]:
            calls={n.func.id for n in ast.walk(fn) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)}
            self.assertIn('get_history',calls)
            self.assertTrue(calls.isdisjoint({'simulate_bb84','record_batch','record_message','record_single'}))

if __name__=='__main__': unittest.main()
