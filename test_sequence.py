import importlib.util
import random
import unittest
from sequence_lab import prepare_sequence, measure_sequence, sift, disclosed_summary, SYMBOLS, random_bob_bases, interception_summary


def fake_measure(bit, ab, bb, eb):
    # Deterministic teaching fixture, not quantum simulation.
    return dict(alice_bit=bit, alice_basis=ab, bob_basis=bb,
                bob_bit=bit if ab==bb else 1-bit, eve_basis=eb, eve_bit=None)


class SequenceTests(unittest.TestCase):
    def test_random_basis_choices(self):
        rng = random.Random(14)
        results = [random_bob_bases(4, rng=rng) for _ in range(200)]
        self.assertEqual(len(set(map(tuple, results))), 16)
        self.assertTrue(all(len(b)==4 for b in results))
        self.assertTrue(all(v in (0,1) for b in results for v in b))
        self.assertIn([0,0,0,0], results)
        self.assertIn([1,1,1,1], results)
        with self.assertRaises(ValueError): random_bob_bases(0)

    def test_mapping(self):
        self.assertEqual(prepare_sequence('-|/\\'), ((0,0),(1,0),(0,1),(1,1)))

    def test_two_retained(self):
        records=measure_sequence(prepare_sequence('||--'), [1,0,1,0], backend=fake_measure)
        rows=sift(records)
        self.assertEqual([r['position'] for r in rows if r['keep']], [2,4])
        self.assertEqual(disclosed_summary(rows)['bob_bits'], '10')

    def test_matching_bases_retain_errors(self):
        records=measure_sequence(prepare_sequence('||--'), [0]*4, backend=fake_measure)
        for r, bit in zip(records,[0,1,1,0]): r['bob_bit']=bit
        rows=sift(records)
        self.assertEqual(sum(r['keep'] for r in rows),4)
        self.assertEqual(disclosed_summary(rows)['qber'],50)

    def test_no_matching_basis(self):
        rows=sift(measure_sequence(prepare_sequence('||--'),[1]*4,backend=fake_measure))
        self.assertIsNone(disclosed_summary(rows)['qber'])
        self.assertEqual(disclosed_summary(rows)['bob_bits'],'')

    def test_invalid_input(self):
        for bad in ('','a','-'*13):
            with self.assertRaises(ValueError): prepare_sequence(bad)
        with self.assertRaises(ValueError): measure_sequence(prepare_sequence('|'),[],backend=fake_measure)

    def test_eve_selection(self):
        records=measure_sequence(prepare_sequence('||--'),[0]*4,True,rng=random.Random(3),backend=fake_measure)
        self.assertTrue(all(r['eve_basis'] in (0,1) for r in records))

    def test_eve_trace_and_retained_error(self):
        def observed(bit, ab, bb, eb):
            # Possible deterministic measurement fixture: matched states survive;
            # incompatible Eve basis gives one of the possible error outcomes.
            measured = bit if eb is None or eb == ab else 0
            return dict(alice_bit=bit, alice_basis=ab, bob_basis=bb,
                        bob_bit=measured, eve_basis=eb, eve_bit=measured if eb is not None else None)
        p = prepare_sequence('||||')
        on = measure_sequence(p,[0]*4,True,rng=random.Random(3),backend=observed)
        off = measure_sequence(p,[0]*4,False,rng=random.Random(3),backend=observed)
        self.assertEqual(interception_summary(on)['intercepted'],4)
        self.assertEqual(interception_summary(on)['incompatible'],2)
        self.assertEqual(len(interception_summary(on)['resent_symbols']),4)
        self.assertEqual(interception_summary(off),dict(intercepted=0,incompatible=0,resent_symbols=[]))
        self.assertEqual(disclosed_summary(sift(on))['errors'],2)
        self.assertEqual(disclosed_summary(sift(on))['count'],4)

    def test_eve_trace_can_have_no_errors(self):
        records=[dict(alice_bit=1,alice_basis=0,bob_basis=0,bob_bit=1,eve_basis=1,eve_bit=0)]
        self.assertEqual(interception_summary(records),dict(intercepted=1,incompatible=1,resent_symbols=['/']))
        self.assertEqual(disclosed_summary(sift(records))['qber'],0)

    @unittest.skipUnless(importlib.util.find_spec('qiskit') and importlib.util.find_spec('qiskit_aer'), 'Qiskit unavailable')
    def test_real_eve_trace(self):
        class AllZ:
            def randrange(self, n): return 0
        records=measure_sequence(prepare_sequence('-|/\\'),[0,0,1,1],True,rng=AllZ())
        self.assertEqual(interception_summary(records)['intercepted'],4)
        self.assertEqual(interception_summary(records)['incompatible'],2)
        self.assertEqual([r['eve_bit'] for r in records[:2]],[0,1])
        self.assertEqual([r['bob_bit'] for r in records[:2]],[0,1])

    @unittest.skipUnless(importlib.util.find_spec('qiskit') and importlib.util.find_spec('qiskit_aer'), 'Qiskit unavailable')
    def test_real_matching_bases(self):
        p=prepare_sequence('-|/\\')
        rows=sift(measure_sequence(p,[0,0,1,1]))
        self.assertEqual(disclosed_summary(rows)['bob_bits'],'0101')
        self.assertEqual(disclosed_summary(rows)['errors'],0)

    @unittest.skipUnless(importlib.util.find_spec('qiskit') and importlib.util.find_spec('qiskit_aer'), 'Qiskit unavailable')
    def test_real_two_retained(self):
        rows=sift(measure_sequence(prepare_sequence('||--'),[1,0,1,0]))
        self.assertEqual(disclosed_summary(rows)['bob_bits'],'10')

if __name__ == '__main__': unittest.main()
