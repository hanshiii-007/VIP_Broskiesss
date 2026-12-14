"""Short, manually encoded BB84 sequence experiment. No secure key is produced."""
import random

# (bit, basis) follows the original optical animation's convention.
STATES = {'-': (0, 0), '|': (1, 0), '/': (0, 1), '\\': (1, 1)}
SYMBOLS = {v: k for k, v in STATES.items()}


def prepare_sequence(symbols):
    if not 1 <= len(symbols) <= 12 or any(s not in STATES for s in symbols):
        raise ValueError('Choose 1 to 12 valid polarization symbols.')
    return tuple(STATES[s] for s in symbols)


def random_bob_bases(count, *, rng=None):
    """Independent fair basis choices; no access to Alice's orientations."""
    if not 1 <= count <= 12:
        raise ValueError('Choose 1 to 12 photons.')
    rng = rng if rng is not None else random
    return [rng.randrange(2) for _ in range(count)]


def measure_sequence(prepared, bob_bases, eve=False, *, rng=None, backend=None):
    """Bob's basis choices are provided independently; measure actual circuits."""
    if not prepared or len(prepared) != len(bob_bases):
        raise ValueError('One Bob basis is required per photon.')
    if any(b not in (0, 1) for b in bob_bases) or any(p not in SYMBOLS for p in prepared):
        raise ValueError('Invalid state or basis.')
    rng = rng if rng is not None else random
    eve_bases = [rng.randrange(2) if eve else None for _ in prepared]
    if backend is None:
        from bb84 import build_circuit, simulator
        from photon_visual import unpack_measurement
        circuits = [build_circuit(bit, ab, bb, eb)
                    for (bit, ab), bb, eb in zip(prepared, bob_bases, eve_bases)]
        result = simulator.run(circuits, shots=1, memory=True).result()
        return [unpack_measurement(result.get_memory(i)[0], bit, ab, bb, eb)
                for i, ((bit, ab), bb, eb) in enumerate(zip(prepared, bob_bases, eve_bases))]
    return [backend(bit, ab, bb, eb) for (bit, ab), bb, eb in zip(prepared, bob_bases, eve_bases)]


def sift(records):
    """Public basis comparison; do not filter bit errors out of sifted keys."""
    return [dict(r, position=i, keep=r['alice_basis'] == r['bob_basis'])
            for i, r in enumerate(records, 1)]


def disclosed_summary(rows):
    """Teaching-only disclosure of all retained bits, not a security sample."""
    kept = [r for r in rows if r['keep']]
    errors = sum(r['alice_bit'] != r['bob_bit'] for r in kept)
    return dict(count=len(kept), errors=errors,
                qber=100 * errors / len(kept) if kept else None,
                alice_bits=''.join(str(r['alice_bit']) for r in kept),
                bob_bits=''.join(str(r['bob_bit']) for r in kept))


def interception_summary(records):
    """Teacher view of observed Eve measurements, separate from Bob's view."""
    attacked = [r for r in records if r['eve_basis'] is not None]
    return dict(intercepted=len(attacked),
                incompatible=sum(r['alice_basis'] != r['eve_basis'] for r in attacked),
                resent_symbols=[SYMBOLS[r['eve_bit'], r['eve_basis']] for r in attacked])
