"""Render measured BB84 records in the animated optical bench."""
import json
from pathlib import Path


def unpack_measurement(memory, bit, alice_basis, bob_basis, eve_basis=None):
    """Qiskit memory displays c1 (Bob) before c0 (Eve)."""
    raw = memory.replace(' ', '')
    if len(raw) != 2 or any(b not in '01' for b in raw):
        raise ValueError('Expected two classical measurement bits')
    return dict(alice_bit=bit, alice_basis=alice_basis, bob_basis=bob_basis,
                eve_basis=eve_basis, eve_bit=int(raw[1]) if eve_basis is not None else None,
                bob_bit=int(raw[0]))


def render_photon(record=None, eve=False, run_id=None, settings=None):
    template = Path(__file__).with_name('photon_view.html').read_text(encoding='utf-8')
    payload = json.dumps(dict(preview=False, record=record, eve=eve, run_id=run_id, settings=settings)).replace('<', '\\u003c')
    return template.replace('__QNET_PAYLOAD__', payload)
