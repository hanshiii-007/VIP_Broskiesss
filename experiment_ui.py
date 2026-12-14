"""Shared QBER display for BB84 and Detection."""
import streamlit as st
from experiment_history import decision
from security import QBER_THRESHOLD, MIN_SAMPLE_SIZE


def qber_feedback(row, *, metrics=True):
    st.caption(f"BB84 run #{row['run']} · {row['source']}")
    if metrics:
        a,b,c=st.columns(3)
        a.metric('Measured QBER', '—' if row['qber'] is None else f"{row['qber']:.2f}%")
        b.metric('Bit errors', f"{row['errors']}/{row['sample']}" if row['sample'] else '—')
        c.metric('Sifted bits', f"{row['sifted']}/{row['qubits']}")
    status, message=decision(row)
    if status=='REJECTED': st.error(message)
    elif status.startswith('SMALL_SAMPLE'): st.warning(message)
    else: st.info(message)
    st.caption(f"{row['method']} · threshold {QBER_THRESHOLD:g}% · minimum {MIN_SAMPLE_SIZE} tested bits. QBER cannot identify Eve uniquely.")
