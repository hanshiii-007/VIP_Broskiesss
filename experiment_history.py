"""One history of completed BB84 experiments; no simulations are run here."""
from security import calculate_qber, QBER_THRESHOLD, MIN_SAMPLE_SIZE

HISTORY_KEY = 'bb84_history_v1'


def decision(row):
    qber, count = row['qber'], row['sample']
    if qber is None:
        return 'NO_ESTIMATE', 'No QBER estimate: no tested sifted bits.'
    if count < MIN_SAMPLE_SIZE:
        if qber >= QBER_THRESHOLD:
            return 'SMALL_SAMPLE_HIGH', 'High observed QBER — possible eavesdropping or disturbance. Sample too small for a reliable security decision.'
        if qber > 0:
            return 'SMALL_SAMPLE_ERRORS', 'Bit errors observed — possible disturbance. Sample too small for a reliable security decision.'
        return 'SMALL_SAMPLE_ZERO', 'No errors observed. Sample too small to rule out Eve.'
    if qber >= QBER_THRESHOLD:
        return 'REJECTED', 'High QBER — possible eavesdropping or noise. Reject under the demo policy.'
    return 'BELOW_THRESHOLD', 'Below the demo threshold. Eve is not ruled out.'


def add_run(state, *, source, method, attack, noise, qubits, sifted, sample, errors,
            seconds=None):
    if not 0 <= sample <= sifted <= qubits:
        raise ValueError('Invalid experiment counts')
    qber = calculate_qber(errors, sample)
    history = state.setdefault(HISTORY_KEY, [])
    row = dict(run=len(history)+1, source=source, method=method, attack=attack,
               noise=noise, qubits=qubits, sifted=sifted, sample=sample,
               errors=errors, qber=qber, seconds=seconds)
    row['status'] = decision(row)[0]
    history.append(row)
    return row


def record_batch(state, result, *, source, attack, noise, seconds=None):
    return add_run(state, source=source, method='Random half of sifted bits',
                   attack=attack, noise=noise, qubits=result['total_qubits'],
                   sifted=result['sifted_bits'], sample=result['sample_size'],
                   errors=result['error_bits'], seconds=seconds)


def record_message(state, records, *, attack, mode, seconds=None):
    kept = [r for r in records if r['alice_basis'] == r['bob_basis']]
    return add_run(state, source='Build a message', method='All sifted bits (teaching) · '+mode,
                   attack=attack, noise=0, qubits=len(records), sifted=len(kept),
                   sample=len(kept), errors=sum(r['alice_bit'] != r['bob_bit'] for r in kept), seconds=seconds)


def record_single(state, record, *, eve):
    return add_run(state, source='Single photon', method='State demonstration only',
                   attack=100 if eve else 0, noise=0, qubits=1,
                   sifted=int(record['alice_basis']==record['bob_basis']), sample=0, errors=0)


def get_history(state):
    return state.get(HISTORY_KEY, [])
