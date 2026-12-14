"""Streamlit teaching UI; Alice and Bob take turns in one browser session."""
import time
import streamlit as st
from experiment_history import record_message, record_batch
from experiment_ui import qber_feedback
from sequence_lab import STATES, SYMBOLS, prepare_sequence, measure_sequence, sift, disclosed_summary, random_bob_bases, interception_summary

LABELS = {'-': '−  Horizontal · 0', '|': '|  Vertical · 1',
          '/': '/  Diagonal · 0', '\\': '\\  Diagonal · 1'}
BASES = {0: '+  Rectilinear', 1: '×  Diagonal'}


def _advance(stage):
    st.session_state['seq_stage'] = stage
    st.rerun()


def _reset():
    for key in list(st.session_state):
        if key.startswith('seq_'):
            del st.session_state[key]
    _advance('alice')


def _tiles(symbols, keep=None):
    # Symbols are from fixed dictionaries, not arbitrary HTML inputs.
    cells = []
    for i, symbol in enumerate(symbols):
        state = STATES[symbol]
        accent = '#60a5fa' if state[1] == 0 else '#b9a2ff'
        verdict = '' if keep is None else ('Retain' if keep[i] else 'Discard')
        edge = accent if keep is None else ('#22c55e' if keep[i] else '#ef4444')
        strike = 'text-decoration:line-through;opacity:.65;' if keep is not None and not keep[i] else ''
        glyph = '−' if symbol == '-' else symbol
        cells.append(f'<div style="min-width:64px;flex:1;max-width:120px;text-align:center;background:#191f29;border:1px solid {edge};border-radius:8px;padding:8px 4px"><div style="font-size:14px;color:#aeb9c8">{i+1}</div><div style="font-size:36px;line-height:1.2;font-weight:600;color:{accent};{strike}">{glyph}</div><div style="font-size:14px;color:{edge}">{verdict or ("+ basis" if state[1]==0 else "× basis")}</div></div>')
    st.markdown('<div style="display:flex;flex-wrap:wrap;gap:8px;margin:8px 0 16px">'+''.join(cells)+'</div>', unsafe_allow_html=True)


def _measure(prepared, bases, mode, eve=None):
    # A resend may change Eve independently of Alice and Bob. Commit only after measurement.
    attack = st.session_state['seq_attack'] if eve is None else bool(eve)
    start = time.perf_counter()
    with st.spinner('Measuring with Qiskit…'):
        records = measure_sequence(prepared, bases, attack)
    st.session_state['seq_seconds'] = time.perf_counter()-start
    st.session_state.pop('seq_history_row', None)
    st.session_state.pop('seq_teacher', None)
    st.session_state['seq_attack'] = attack
    st.session_state['seq_records'] = records
    st.session_state['seq_measurement_mode'] = mode
    st.session_state['seq_round'] = st.session_state.get('seq_round', 0) + 1
    _advance('received')


def sequence_page():
    st.subheader('Build a polarization message')
    st.caption('Choose photons as Alice, hand over to Bob, then compare bases. This is a short learning experiment, not encrypted messaging.')
    stage = st.session_state.get('seq_stage', 'alice')
    steps = {'alice': 1, 'bob': 2, 'received': 3, 'sifted': 4}
    st.progress(steps[stage]/4, text=f'Step {steps[stage]} of 4 · '+{'alice':'Prepare','bob':'Choose measurement bases','received':'Measure','sifted':'Sift'}[stage])
    if stage == 'alice':
        left, right = st.columns([1, 1.7], gap='large')
        with left:
            n = st.selectbox('Number of photons', [4, 6, 8, 10, 12], key='seq_n')
            st.caption('Choose one orientation for each photon. + basis: − or |. × basis: / or \\.')
            eve = st.toggle('Eve Mode · intercept every photon', key='seq_eve')
            st.caption('ON: Eve measures and resends every photon in an independently random basis. OFF: no interception. Bob does not know this setting.')
            if eve:
                st.warning('Eve enabled for the next transmission. Expected batch QBER: 25% (zero noise). A short sequence may still have no errors.')
        with right:
            st.markdown('**Hospital (Alice) · private preparation**')
            symbols = []
            for start in range(0, n, 4):
                cols = st.columns(min(4, n-start))
                for j, col in enumerate(cols, start):
                    with col:
                        symbols.append(st.selectbox(f'Photon {j+1}', list(STATES), index=[1,1,0,0][j%4], format_func=LABELS.get, key=f'seq_symbol_{j}'))
            _tiles(symbols)
            if st.button('Send photons to Bob', type='primary', use_container_width=True):
                st.session_state['seq_prepared'] = prepare_sequence(symbols)
                st.session_state['seq_attack'] = bool(eve)
                _advance('bob')
        st.caption('The sequence is hidden from Bob’s screen after sending. Two roles share this browser; this is not a real private channel.')
        return
    prepared = st.session_state['seq_prepared']
    n = len(prepared)
    if stage == 'bob':
        left, right = st.columns([1, 1.7], gap='large')
        with left:
            st.markdown('**Secure Server (Bob) · measurement**')
            st.info(f'{n} photons received. Alice’s orientations and bases are hidden.')
            st.caption('Bob independently chooses + or × for every photon. Alice’s choices are not used to select his bases.')
        with right:
            st.markdown('**Automatic random measurement**')
            st.caption('Every transmission uses fresh, independent 50/50 basis choices. All, some, or none may match.')
            if st.button('Let Bob measure randomly', type='primary', use_container_width=True):
                _measure(prepared, random_bob_bases(n), 'Random (BB84)')
            with st.expander('Optional learning mode · choose Bob’s bases'):
                bases = []
                for start in range(0, n, 4):
                    for j, col in enumerate(st.columns(min(4, n-start)), start):
                        with col:
                            bases.append(st.radio(f'Photon {j+1}', [0,1], index=[1,0,1,0][j%4], format_func=BASES.get, key=f'seq_basis_{j}'))
                if st.button('Measure with selected bases', use_container_width=True):
                    _measure(prepared, bases, 'Manual learning mode')
    else:
        records = st.session_state['seq_records']
        symbols = [SYMBOLS[r['bob_bit'], r['bob_basis']] for r in records]
        st.markdown('**Secure Server (Bob) · measured orientations**')
        st.caption(f"Transmission #{st.session_state.get('seq_round', 1)} · {st.session_state.get('seq_measurement_mode', 'Measurement')}")
        if stage == 'received':
            _tiles(symbols)
            st.caption('Bob knows his measurement results, but not whether the preparation bases match. This short teaching experiment discloses all retained bits for QBER; it does not produce a secret key.')
            if st.button('Compare bases & calculate QBER', type='primary', use_container_width=True):
                st.session_state['seq_history_row'] = record_message(st.session_state, records, attack=100 if st.session_state['seq_attack'] else 0, mode=st.session_state['seq_measurement_mode'], seconds=st.session_state.get('seq_seconds'))
                _advance('sifted')
        else:
            rows = sift(records)
            keep = [r['keep'] for r in rows]
            _tiles(symbols, keep)
            st.table([{'Position':r['position'], 'Alice basis':BASES[r['alice_basis']], 'Bob basis':BASES[r['bob_basis']], 'Bob orientation':symbols[i], 'Decision':'Retain' if r['keep'] else 'Discard'} for i,r in enumerate(rows)])
            kept = [s for s,k in zip(symbols,keep) if k]
            a,b = st.columns(2)
            a.metric('Retained photons', f'{len(kept)}/{n}')
            b.metric('Discarded photons', n-len(kept))
            st.markdown('**Bob’s sifted orientations · teaching sample**')
            if kept:
                _tiles(kept)
                st.code(''.join(str(STATES[s][0]) for s in kept), language=None)
            else:
                st.info('No matching bases. No sifted bits were obtained.')
            st.caption('Only bases are exchanged during sifting. Equal bases are retained even if the measured bit is wrong.')
            if st.session_state.get('seq_measurement_mode') == 'Random (BB84)':
                st.caption(f'Expected retained: {n/2:g} of {n} on average, not a fixed count. All {n} bases match with probability {(0.5**n)*100:.3g}%.')
            st.divider()
            st.markdown('**QBER · security observation**')
            qber_feedback(st.session_state['seq_history_row'])
            st.caption('Saved to Detection and Analytics. The warning uses only tested bit errors, not the simulator’s Eve setting.')
            st.divider()
            if st.checkbox('Show Eve’s actual activity · teacher view', key='seq_teacher'):
                st.markdown('**Eve Mode · experiment results (teacher view)**')
                trace = interception_summary(rows)
                if trace['intercepted']:
                    st.warning('Eve ON · intercept-and-resend was applied to this transmission.')
                else:
                    st.info('Eve OFF · no photons intercepted in this transmission.')
                a,b = st.columns(2)
                a.metric('Intercepted photons', f"{trace['intercepted']}/{n}")
                b.metric('Eve used incompatible basis', trace['incompatible'])
                if trace['intercepted']:
                    st.caption('Eve measures and prepares a new photon in the observed state. An incompatible basis projects the original state into a different polarization; a compatible basis preserves it in the ideal model.')
                    st.table([{'Position':r['position'], 'Alice basis':BASES[r['alice_basis']],
                               'Eve basis':BASES[r['eve_basis']],
                               'Eve resends':SYMBOLS[r['eve_bit'],r['eve_basis']],
                               'Bob measures':SYMBOLS[r['bob_bit'],r['bob_basis']],
                               'State': 'Changed' if r['eve_basis']!=r['alice_basis'] else 'Preserved'}
                              for r in rows if r['eve_basis'] is not None])
                    st.caption('This is a simulator-only view of Eve’s private measurements, not information available to Bob in real QKD.')
                st.caption('Expected QBER with random Eve bases: 0% OFF, 25% ON (zero noise). Interception is not the same as a bit error.')
                if st.checkbox('Reveal Alice’s bits & show actual errors (teaching only)', key='seq_disclose'):
                    summary = disclosed_summary(rows)
                    st.markdown('**Alice’s original orientations · revealed**')
                    _tiles([SYMBOLS[r['alice_bit'],r['alice_basis']] for r in rows],keep)
                    st.write('Alice sifted bits:', summary['alice_bits'] or 'None')
                    st.write('Bob sifted bits:', summary['bob_bits'] or 'None')
                    st.table([{'Position':r['position'],
                               'Alice sends':SYMBOLS[r['alice_bit'],r['alice_basis']],
                               'Eve resends':SYMBOLS[r['eve_bit'],r['eve_basis']] if r['eve_basis'] is not None else '—',
                               'Bob measures':SYMBOLS[r['bob_bit'],r['bob_basis']],
                               'Result': 'Discard · basis mismatch' if not r['keep'] else ('ERROR · retained' if r['alice_bit']!=r['bob_bit'] else 'Correct · retained')}
                              for r in rows])
                    if trace['intercepted']:
                        with st.expander('Replay a photon’s actual interception'):
                            import streamlit.components.v1 as components
                            from photon_visual import render_photon
                            positions = [r['position'] for r in rows if r['eve_basis'] is not None]
                            selected = st.selectbox('Photon to replay', positions, key='seq_replay_position')
                            record = rows[selected-1]
                            components.html(render_photon(record, True, f"{st.session_state['seq_round']}-{selected}", settings=dict(bit=record['alice_bit'],ab=record['alice_basis'],eve=True)),height=290,scrolling=True)
                    if summary['qber'] is not None:
                        st.metric('Disclosed sifted-bit error rate', f"{summary['qber']:.1f}%")
                        st.caption(f"{summary['errors']} errors among {summary['count']} retained bits. Tiny, fully disclosed teaching sample; not a security decision or usable secret key.")
                        if trace['intercepted'] and not summary['errors']:
                            st.info('Eve really intercepted these photons, but this short retained sample happened to have zero errors. Try another transmission or the larger QBER comparison below.')
                    else:
                        st.caption('Error rate undefined: no retained bits.')
    if stage == 'sifted':
        current_eve = st.session_state['seq_attack']
        a,b = st.columns(2)
        with a:
            if st.button('Resend same sequence · random Bob', key='seq_repeat', type='primary', use_container_width=True):
                st.session_state.pop('seq_disclose', None)
                _measure(prepared, random_bob_bases(n), 'Random (BB84)')
        with b:
            if st.button('Resend with Eve '+('OFF' if current_eve else 'ON'), key='seq_repeat_switch', use_container_width=True):
                st.session_state.pop('seq_disclose', None)
                _measure(prepared, random_bob_bases(n), 'Random (BB84)', eve=not current_eve)
        st.caption('Both buttons prepare fresh photons with Alice’s original choices and fresh random Bob bases. The second button also switches Eve for the new transmission.')
        with st.expander('Compare Eve OFF / ON · larger QBER experiment'):
            st.caption('Two independent standard BB84 batches of 2,000 random photons each, zero noise. This comparison is separate from your short message.')
            if st.button('Run Qiskit QBER comparison', key='seq_compare'):
                from bb84 import simulate_bb84
                with st.spinner('Running two Qiskit batches…'):
                    results = []
                    for rate in (0,1):
                        start = time.perf_counter()
                        result = simulate_bb84(2000, attack_rate=rate, noise_rate=0)
                        results.append(record_batch(st.session_state, result, source='Message lab · Eve comparison', attack=rate*100, noise=0, seconds=time.perf_counter()-start))
                    st.session_state['seq_comparison'] = results
            results = st.session_state.get('seq_comparison')
            a,b = st.columns(2)
            for col,label,theory,i in [(a,'Eve OFF',0,0),(b,'Eve ON',25,1)]:
                with col:
                    result = results[i] if results else None
                    qber = result['qber'] if result else None
                    st.metric(label+' · measured', '—' if qber is None else f'{qber:.2f}%')
                    st.caption(f'Theory: {theory}%')
                    if result:
                        st.caption(f"{result['errors']}/{result['sample']} sampled bits in error")
                        qber_feedback(result, metrics=False)
    if st.button('Start a new sequence', key='seq_reset'):
        _reset()
