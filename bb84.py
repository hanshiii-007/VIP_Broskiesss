"""BB84 measurement simulation with optional per-qubit educational records."""
import random
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from security import evaluate_link

simulator = AerSimulator()


def encode_qubit(qc, bit, basis):
    if bit == 1:
        qc.x(0)
    if basis == 1:
        qc.h(0)


def build_circuit(bit, alice_basis, bob_basis, eve_basis=None):
    qc = QuantumCircuit(1, 2)
    encode_qubit(qc, bit, alice_basis)
    if eve_basis is not None:
        qc.barrier()
        if eve_basis:
            qc.h(0)
        qc.measure(0, 0)
        if eve_basis:
            qc.h(0)
    qc.barrier()
    if bob_basis:
        qc.h(0)
    qc.measure(0, 1)
    return qc


def summarize_records(records, rng, include_details=False):
    sifted = [i for i, r in enumerate(records) if r['alice_basis'] == r['bob_basis']]
    sample = set(rng.sample(sifted, len(sifted) // 2))
    errors = sum(records[i]['alice_bit'] != records[i]['bob_bit'] for i in sample)
    qber, status = evaluate_link(errors, len(sample))
    out = {'total_qubits': len(records), 'sifted_bits': len(sifted),
           'sample_size': len(sample), 'error_bits': errors, 'qber': qber, 'status': status}
    if include_details:
        kept = set(sifted)
        out['records'] = [dict(r, index=i+1, stage='Discarded' if i not in kept else
                               'QBER sample (disclosed)' if i in sample else 'Candidate bit (unverified)')
                          for i, r in enumerate(records)]
        out['remaining_bits'] = len(sifted) - len(sample)
    return out


def simulate_bb84(num_qubits=2000, attack_rate=0.0, noise_rate=0.0, include_details=False):
    if not isinstance(num_qubits, int) or num_qubits < 2:
        raise ValueError('At least 2 qubits required')
    if not 0 <= attack_rate <= 1 or not 0 <= noise_rate <= 1:
        raise ValueError('Rates must be between 0 and 1')
    circuits, records = [], []
    for _ in range(num_qubits):
        bit, ab, bb = (random.randint(0, 1) for _ in range(3))
        eb = random.randint(0, 1) if random.random() < attack_rate else None
        circuits.append(build_circuit(bit, ab, bb, eb))
        records.append({'alice_bit': bit, 'alice_basis': ab, 'bob_basis': bb, 'eve_basis': eb})
    result = simulator.run(circuits, shots=1, memory=True).result()
    for i, record in enumerate(records):
        memory = result.get_memory(i)[0].replace(' ', '')
        flip = random.random() < noise_rate
        record.update(bob_bit=int(memory[0]) ^ int(flip),
                      eve_bit=int(memory[1]) if record['eve_basis'] is not None else None,
                      noise_flip=flip)
    return summarize_records(records, random, include_details)


if __name__ == '__main__':
    for attack in (0.0, 0.5, 1.0):
        print(f'Eve interception: {attack * 100}%')
        print(simulate_bb84(attack_rate=attack))
