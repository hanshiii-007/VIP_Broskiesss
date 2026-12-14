import unittest
from integration import run_network, LINKS
from security import evaluate_link


def fake_bb84(num_qubits, attack_rate, noise_rate):
    # Deterministic synthetic measurements to test routing, not Qiskit.
    sample_size = 500
    errors = round(sample_size * (noise_rate + (1 - 2 * noise_rate) * attack_rate / 4))
    qber, status = evaluate_link(errors, sample_size)
    return {'qber': qber, 'status': status, 'sample_size': sample_size,
            'error_bits': errors, 'total_qubits': num_qubits, 'sifted_bits': 1000}


class IntegrationTests(unittest.TestCase):
    def check_route(self, attacks, expected, distance):
        _, route, actual_distance, _ = run_network(attacks, simulator=fake_bb84)
        self.assertEqual(route, expected)
        self.assertEqual(actual_distance, distance)

    def test_normal(self):
        self.check_route({}, ['Alice', 'Relay1', 'Bob'], 20)

    def test_primary_attack(self):
        self.check_route({LINKS[0]: 1}, ['Alice', 'Relay2', 'Bob'], 30)

    def test_both_routes_attacked(self):
        self.check_route({LINKS[0]: 1, LINKS[2]: 1}, [], None)

    def test_restored(self):
        run_network({LINKS[0]: 1, LINKS[2]: 1}, simulator=fake_bb84)
        self.check_route({}, ['Alice', 'Relay1', 'Bob'], 20)

    def test_threshold(self):
        self.assertEqual(evaluate_link(55, 500), (11.0, 'REJECTED'))

    def test_missing_sample(self):
        self.assertEqual(evaluate_link(0, 0), (None, 'REJECTED'))

    def test_insufficient_sample_excluded(self):
        def insufficient(**kwargs):
            return {'qber': 0.0, 'status': 'REJECTED', 'sample_size': 20, 'error_bits': 0}
        self.assertEqual(run_network({}, simulator=insufficient)[1], [])

    def test_every_link_measured(self):
        calls = []
        def recording(**kwargs):
            calls.append(kwargs)
            return fake_bb84(**kwargs)
        network, route, _, _ = run_network({}, simulator=recording)
        self.assertEqual(len(calls), 4)
        self.assertTrue(all(d['qber'] == 0 for _, _, d in network.graph.edges(data=True)))

if __name__ == '__main__':
    unittest.main(verbosity=2)
