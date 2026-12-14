"""Interactive educational page for Q-Net Guardian."""
import csv
import io
import time
import streamlit as st
import plotly.graph_objects as go
from bb84 import simulate_bb84, build_circuit
from security import QBER_THRESHOLD, MIN_SAMPLE_SIZE


def theoretical_qber(attack, noise):
    return 100 * (noise + (1 - 2 * noise) * attack / 4)


def basis_name(basis):
    return '—' if basis is None else 'X' if basis else 'Z'


def state_name(bit, basis):
    return ('|+⟩' if bit == 0 else '|−⟩') if basis else f'|{bit}⟩'


def display_rows(records):
    return [{'Qubit': r['index'], 'Alice bit': r['alice_bit'], 'Alice basis': basis_name(r['alice_basis']),
             'State': state_name(r['alice_bit'], r['alice_basis']), 'Eve basis': basis_name(r['eve_basis']),
             'Eve bit': str(r['eve_bit']) if r['eve_bit'] is not None else '—', 'Bob basis': basis_name(r['bob_basis']),
             'Bob bit': r['bob_bit'], 'Noise flip': 'Yes' if r['noise_flip'] else 'No',
             'Decision': r['stage'], 'Sample error': ('Yes' if r['alice_bit'] != r['bob_bit'] else 'No')
             if r['stage'] == 'QBER sample (disclosed)' else '—'} for r in records]


def render_lab():
    st.header('BB84 Quantum Laboratory')
    st.caption('Prepare → intercept (optional) → measure → sift → estimate QBER')
    with st.expander('1 · Explore the four BB84 quantum states', expanded=True):
        c1, c2, c3 = st.columns(3)
        bit = c1.radio('Alice bit', [0, 1], horizontal=True, key='explore_bit')
        ab = c2.radio('Alice basis', [0, 1], format_func=basis_name, horizontal=True, key='explore_ab')
        bb = c3.radio('Bob basis', [0, 1], format_func=basis_name, horizontal=True, key='explore_bb')
        st.write(f'Alice prepares **{state_name(bit, ab)}**. Bob measures in the **{basis_name(bb)}** basis.')
        st.code(str(build_circuit(bit, ab, bb).draw(output='text')), language='text')
        p0 = (1 - bit) * 100 if ab == bb else 50
        p1 = 100 - p0
        st.write(f'Ideal probabilities without Eve/noise: P(0) = {p0}%, P(1) = {p1}%.')
        st.info('Matching bases: retain during sifting.' if ab == bb else 'Different bases: discard during sifting.')
    st.subheader('2 · Run a BB84 experiment')
    with st.form('lab_controls'):
        n = st.select_slider('Number of transmitted qubits', options=[500, 1000, 2000, 4000], value=2000)
        a = st.slider('Eve interception (%)', 0, 100, 0)
        noise = st.slider('Background measurement bit errors (%)', 0, 25, 0)
        go_button = st.form_submit_button('Run BB84 experiment')
    if go_button:
        st.session_state.pop('lab_run', None)
        try:
            with st.spinner('Executing quantum circuits with Qiskit Aer…'):
                start = time.perf_counter()
                result = simulate_bb84(n, a / 100, noise / 100, include_details=True)
                st.session_state.lab_run = (result, a, noise, time.perf_counter() - start)
        except Exception as exc:
            st.error('BB84 experiment failed. No result accepted.')
            st.exception(exc)
            return
    if 'lab_run' not in st.session_state:
        st.info('Choose your settings and run an experiment to see actual measurements.')
        return
    result, a, noise, elapsed = st.session_state.lab_run
    qber = result['qber']
    theory = theoretical_qber(a / 100, noise / 100)
    st.caption(f'Last run: {result["total_qubits"]} qubits · Eve {a}% · noise {noise}% · {elapsed:.2f} s')
    c1, c2, c3, c4 = st.columns(4)
    c1.metric('Measured QBER', 'N/A' if qber is None else f'{qber:.2f}%')
    c2.metric('Expected QBER', f'{theory:.2f}%')
    c3.metric('Sifted bits', result['sifted_bits'])
    c4.metric('Sample errors', f'{result["error_bits"]}/{result["sample_size"]}')
    if result['status'] == 'REJECTED':
        reason = 'Insufficient sample' if result['sample_size'] < MIN_SAMPLE_SIZE else 'High QBER'
        st.error(f'{reason}: exchange rejected by the demonstration policy.')
    else:
        st.success('Below demo threshold. Candidate bits may proceed to further key processing; secrecy not established.')
    fig = go.Figure(go.Bar(x=['Measured', 'Theoretical'], y=[qber, theory], marker_color=['#38bdf8', '#a78bfa']))
    fig.add_hline(y=QBER_THRESHOLD, line_dash='dash', line_color='#ef4444', annotation_text='Demo threshold')
    fig.update_layout(yaxis_title='QBER (%)', yaxis_range=[0, max(30, (qber or 0)+5, theory+5)], height=300)
    st.plotly_chart(fig, use_container_width=True)
    st.subheader('3 · Inspect the measured qubits and key sifting')
    records = result['records']
    rows = display_rows(records)
    view = st.selectbox('Show records', ['All qubits', 'Matching bases', 'QBER sample (disclosed)', 'Candidate bit (unverified)', 'Discarded'])
    if view == 'Matching bases':
        shown = [r for r in rows if r['Decision'] != 'Discarded']
    elif view == 'All qubits':
        shown = rows
    else:
        shown = [r for r in rows if r['Decision'] == view]
    st.dataframe(shown, hide_index=True, use_container_width=True, height=340)
    index = st.number_input('Inspect circuit for qubit number', min_value=1, max_value=len(records), value=1, step=1)
    r = records[index-1]
    st.code(str(build_circuit(r['alice_bit'], r['alice_basis'], r['bob_basis'], r['eve_basis']).draw(output='text')), language='text')
    st.caption('Classical bit 0 stores Eve’s measurement if intercepted; bit 1 stores Bob’s raw measurement. The noise model optionally flips Bob’s bit after the circuit.')
    c1, c2, c3 = st.columns(3)
    c1.metric('Discarded (basis mismatch)', result['total_qubits'] - result['sifted_bits'])
    c2.metric('Public QBER sample', result['sample_size'])
    c3.metric('Remaining candidate bits', result['remaining_bits'])
    st.caption('The sample is disclosed and excluded from remaining candidates. Rejected runs must discard all candidates. This laboratory intentionally reveals simulated bits for education; it does not implement authenticated discussion, reconciliation or privacy amplification.')
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    st.download_button('Export educational experiment CSV', output.getvalue(), 'bb84_experiment.csv', 'text/csv')
    st.subheader('4 · Why quantum eavesdropping is different')
    left, right = st.columns(2)
    left.info('Classical: passive copying need not change the original bits. Classical encryption can still protect confidentiality.')
    right.info('BB84: intercept-and-resend introduces statistically measurable disturbances. Full interception gives an expected 25% QBER with no noise.')
    st.caption('Noise can also raise QBER; low measured QBER is not proof of no eavesdropper.')
