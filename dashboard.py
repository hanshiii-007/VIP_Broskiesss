"""Minimal, one-feature-at-a-time Q-Net Guardian dashboard."""
import time
import random
import streamlit.components.v1 as components
from photon_visual import unpack_measurement, render_photon
from sequence_ui import sequence_page
from experiment_history import get_history, record_batch, record_single
from experiment_ui import qber_feedback
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from qiskit_aer import AerSimulator
from bb84 import build_circuit, simulate_bb84
from integration import LINKS, run_network
from security import link_status, QBER_THRESHOLD, MIN_SAMPLE_SIZE

BG = '#101318'
SURFACE = '#191f29'
TEXT = '#f1f5f9'
MUTED = '#94a3b8'
BLUE = '#60a5fa'
GREEN = '#22c55e'
RED = '#ef4444'

DISPLAY_NAMES = {
    'Alice': 'Hospital',
    'Bob': 'Secure Server',
    'Relay1': 'Relay 1',
    'Relay2': 'Relay 2',
    'Eve': 'Interceptor',
}

def display_name(node):
    return DISPLAY_NAMES.get(node, node)

def display_link(u, v):
    return f'{display_name(u)} → {display_name(v)}'

st.set_page_config(page_title='Q-Net Guardian', layout='wide', initial_sidebar_state='collapsed')
st.markdown('''<style>
.stApp, [data-testid="stHeader"] {background:#101318;}
.block-container {max-width:1320px;padding-top:3.8rem;padding-bottom:2rem;}
h1,h2,h3 {letter-spacing:-.025em;}
[data-testid="stHeading"] h1 {font-size:2.65rem;}
[data-testid="stHeading"] h3, h3 {font-size:1.85rem;}
[data-testid="stWidgetLabel"] p, [data-testid="stRadio"] label p,
[data-testid="stRadio"] label span, [data-testid="stMarkdownContainer"] p,
[data-testid="stSelectbox"] [data-baseweb="select"] {font-size:19px;line-height:1.45;}
[data-testid="stCaptionContainer"] p {font-size:16px;color:#aeb9c8;}
[data-testid="stMetricLabel"] p {font-size:18px;}
[data-testid="stMetricValue"] {font-size:2.15rem;}
[data-testid="stMetricValue"] > div {white-space:normal;overflow:visible;text-overflow:clip;}
.stButton button p, [data-testid="stFormSubmitButton"] button p,
[data-testid="stDownloadButton"] button p {font-size:18px;font-weight:600;}
[data-testid="stSlider"] [data-testid="stThumbValue"] {font-size:17px;}
[data-testid="stCodeBlock"] code {font-size:17px;}
[data-testid="stMetric"] {background:#191f29;border:1px solid #303640;border-radius:8px;padding:16px;}
[data-testid="stMetricValue"] {font-variant-numeric:tabular-nums;}
[data-testid="stRadio"] div[role="radiogroup"] {gap:1.5rem;flex-wrap:wrap;}
[data-testid="stExpander"] {border-color:#303640;}
.stButton button {border-radius:6px;}
hr {border-color:#303640;}
</style>''', unsafe_allow_html=True)


def figure_layout(fig, height=330):
    fig.update_layout(paper_bgcolor=BG, plot_bgcolor=BG, font=dict(color=TEXT,size=17),
                      height=height, margin=dict(l=20,r=20,t=20,b=20),
                      legend=dict(orientation='h', y=-0.23, font=dict(size=16)),
                      xaxis=dict(gridcolor='#303640',tickfont=dict(size=16)), yaxis=dict(gridcolor='#303640',tickfont=dict(size=16)))
    return fig


def qber_text(value):
    return '—' if value is None else f'{value:.2f}%'


def expected_qber(attack, noise):
    return 100*(noise+(1-2*noise)*attack/4)


def bb84_page():
    experiment = st.radio('BB84 experiment', ['Build a message', 'Single photon & QBER'], horizontal=True, key='bb84_experiment')
    if experiment == 'Build a message':
        sequence_page()
        return
    st.subheader('Quantum transmission')
    left,right=st.columns([1,1.7],gap='large')
    names={0:'Z (+)',1:'X (×)'}
    with left:
        bit=st.radio('Hospital bit',[0,1],horizontal=True,key='ph_bit')
        ab=st.radio('Hospital basis',[0,1],format_func=names.get,horizontal=True,index=1,key='ph_ab')
        bb=st.radio('Server basis',[0,1],format_func=names.get,horizontal=True,index=1,key='ph_bb')
        eve=st.toggle('Eve Mode · Interceptor',key='ph_eve')
        eb_choice=st.selectbox('Interceptor basis',['Random','Rectilinear (+)','Diagonal (×)'],disabled=not eve,key='ph_eb')
        settings=(bit,ab,bb,eve,eb_choice if eve else 'Disabled')
        st.caption('Z = rectilinear; X = diagonal. Eve ON intercepts this photon.')
        if st.button('Transmit photon',type='primary',use_container_width=True):
            eb=(random.randint(0,1) if eb_choice=='Random' else int(eb_choice=='Diagonal (×)')) if eve else None
            qc=build_circuit(bit,ab,bb,eb)
            memory=AerSimulator().run(qc,shots=1,memory=True).result().get_memory(0)[0]
            st.session_state['photon_record']=unpack_measurement(memory,bit,ab,bb,eb)
            st.session_state['photon_settings']=settings
            st.session_state['photon_run_id']=time.time_ns()
            record_single(st.session_state, st.session_state['photon_record'], eve=eve)
    with right:
        record=st.session_state.get('photon_record') if st.session_state.get('photon_settings')==settings else None
        components.html(render_photon(record,eve,st.session_state.get('photon_run_id'),settings=dict(bit=bit,ab=ab,eve=eve)),height=290,scrolling=True)
        if record is not None:
            st.caption('Animation replays the measured Qiskit outcome below.')
        a,b=st.columns(2)
        a.metric('Measured bit','—' if record is None else record['bob_bit'])
        b.metric('Sifting decision','—' if record is None else 'Retain' if ab==bb else 'Discard')
        if record is not None:
            with st.expander('Quantum circuit'):
                st.code(str(build_circuit(bit,ab,bb,record['eve_basis']).draw(output='text')),language=None)
    with st.expander('Quantum state and phase · learn more'):
        st.latex(r'|0\rangle=(1,0)^T,\quad |1\rangle=(0,1)^T')
        st.latex(r'|+\rangle=\frac{1}{\sqrt{2}}(1,1)^T,\quad |-\rangle=\frac{1}{\sqrt{2}}(1,-1)^T')
        st.caption('The minus sign is a relative phase of π, not a negative probability. Both X states give 50/50 outcomes in Z; X measurement distinguishes them perfectly. Polarization drawings represent a choice of encoding, not a classical mixture or a physical photon trajectory.')
        st.latex(r'P(j)=|\langle j_b|\psi\rangle|^2')
        st.caption('Measurement projects the state onto the observed basis vector. Eve prepares that measured state again. Matching bases preserve an ideal state; incompatible bases give random outcomes.')
        answer=st.radio('Predict: what happens when Eve measures |+⟩ in Z?', ['Choose an answer','Always obtains 0','0 or 1 with equal probability','The photon stays in |+⟩'],key='phase_quiz')
        if answer=='0 or 1 with equal probability': st.success('Correct. Eve resends |0⟩ or |1⟩; Bob measuring X may get an error.')
        elif answer!='Choose an answer': st.info('Try again: both computational-basis amplitudes have squared magnitude 1/2.')
    st.divider()
    st.subheader('QBER comparison')
    c,d=st.columns([1,1.7],gap='large')
    with c:
        st.caption('2,000 random qubits per mode · zero noise')
        if st.button('Compare Eve OFF / ON',type='primary',use_container_width=True):
            with st.spinner('Running two Qiskit experiments…'):
                results=[]
                for rate in (0,1):
                    start=time.perf_counter(); r=simulate_bb84(2000,rate,0)
                    results.append(record_batch(st.session_state, r, source='Single photon lab · Eve comparison', attack=rate*100, noise=0, seconds=time.perf_counter()-start))
                st.session_state['eve_comparison']=results
        st.caption('Single photons illustrate state collapse; batches estimate QBER. The comparison uses random bases, not the single-photon settings.')
        st.latex(r'QBER=100\frac{\mathrm{errors}}{\mathrm{sampled\ bits}}')
    with d:
        results=st.session_state.get('eve_comparison')
        fig=go.Figure()
        fig.add_bar(x=['Eve OFF','Eve ON'],y=[0,25],name='Theory',marker_color='#475569')
        if results:
            fig.add_bar(x=['Eve OFF','Eve ON'],y=[r['qber'] for r in results],name='Qiskit',marker_color=[GREEN,RED],text=[qber_text(r['qber']) for r in results],textposition='outside',cliponaxis=False)
        fig.add_hline(y=QBER_THRESHOLD,line_color=RED,line_dash='dash',annotation_text='11% demo threshold',annotation_font_size=15)
        figure_layout(fig,300); fig.update_layout(barmode='group',margin=dict(l=45,r=20,t=25,b=65)); fig.update_yaxes(title='QBER (%)',range=[0,max(32, max((r['qber'] or 0 for r in results),default=0)+5) if results else 32])
        st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False})
        if results:
            a,b=st.columns(2); a.metric('Eve OFF · measured',qber_text(results[0]['qber'])); b.metric('Eve ON · measured',qber_text(results[1]['qber']))
            st.caption('Sample: '+ ' · '.join(f'{label}: {r["errors"]}/{r["sample"]} errors' for label,r in zip(('OFF','ON'),results)))
            for row in results: qber_feedback(row, metrics=False)
    with st.expander('Batch key sifting and noise'):
        attack=st.slider('Interception (%)',0,100,100 if eve else 0,5,key=f'batch_attack_{int(eve)}',help='Batch setting, independent of the single-photon Eve controls.')
        n=st.selectbox('Number of batch photons',[2000,4000],key='batch_n')
        noise=st.slider('Independent bit-flip noise (%)',0,25,0,key='batch_noise',help='Model: flip the measured Bob bit independently. This is not a full optical-channel noise model.')
        st.latex(r'Q_{\rm expected}=100[n+(1-2n)a/4]')
        st.caption('a = interception fraction; n = independent post-measurement bit-flip probability.')
        st.caption(f'Expected QBER for current batch settings: {expected_qber(attack/100,noise/100):.2f}% · noise alone can cause errors.')
        if st.button(f'Send {n:,} random qubits',key='batch'):
            with st.spinner('Measuring qubits…'):
                start=time.perf_counter()
                result=simulate_bb84(n,attack_rate=attack/100,noise_rate=noise/100,include_details=True)
                st.session_state['batch_result']=result
                st.session_state['batch_history_row']=record_batch(st.session_state, result, source='BB84 batch', attack=attack, noise=noise, seconds=time.perf_counter()-start)
        batch=st.session_state.get('batch_result')
        if batch:
            row=st.session_state['batch_history_row']
            st.caption(f'Last batch: {row["attack"]}% interception · {row["noise"]}% bit-flip noise')
            qber_feedback(row)
            a,b,c=st.columns(3); a.metric('Sifted',batch['sifted_bits']); b.metric('Disclosed sample',batch['sample_size']); c.metric('Candidate bits',batch['remaining_bits'])
            table=pd.DataFrame(batch['records'])[['index','alice_bit','alice_basis','eve_basis','eve_bit','bob_basis','bob_bit','noise_flip','stage']]
            for column in ['alice_basis','bob_basis','eve_basis']:
                table[column]=table[column].map({0:'Z (+)',1:'X (×)'}).fillna('—')
            table=table.rename(columns={'index':'Qubit','alice_bit':'Hospital bit','alice_basis':'Hospital basis','eve_basis':'Interceptor basis','eve_bit':'Interceptor bit','bob_basis':'Server basis','bob_bit':'Server bit','noise_flip':'Noise flip','stage':'Stage'})
            st.dataframe(table,hide_index=True,use_container_width=True,height=260)
            st.caption('Educational records only; candidate bits are not a final secret key.')


def detection_page():
    st.subheader('Interception detection')
    history=get_history(st.session_state)
    if not history:
        st.info('No BB84 experiments yet. Complete a message transmission or run a batch in BB84 to see its detection results here.')
        return
    left,right=st.columns([1,1.7],gap='large')
    with left:
        st.caption('Uses recorded BB84 results only. No new simulation is run here.')
        by_id={r['run']:r for r in history}
        run=st.selectbox('BB84 experiment', list(by_id)[::-1], format_func=lambda i: f"#{i} · {by_id[i]['source']}", key=f'detect_history_{history[-1]["run"]}')
        row=by_id[run]
        st.metric('Transmitted photons',row['qubits'])
        st.metric('Tested bits',row['sample'])
        with st.expander('Simulator settings · teaching view'):
            st.write(f"Interception: {row['attack']:g}% · noise: {row['noise']:g}%")
            st.caption('These settings are ground truth for teaching, not inputs to the QBER warning.')
    with right:
        qber_feedback(row)
        if row['qber'] is not None:
            fig=go.Figure(go.Bar(x=['Measured QBER'],y=[row['qber']],marker_color=RED if row['qber']>=QBER_THRESHOLD else GREEN,width=.4,text=[qber_text(row['qber'])],textposition='outside',cliponaxis=False))
            fig.add_hline(y=QBER_THRESHOLD,line_dash='dash',line_color=RED,annotation_text='11% demo threshold')
            figure_layout(fig,300); fig.update_yaxes(title='QBER (%)',range=[0,max(30,row['qber']+8)])
            st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False})
        else:
            st.caption('There is no measured QBER to plot for this run.')
    st.caption('Return to BB84 to collect more data. A high error rate indicates disturbance, not certain identification of Eve.')


def network_figure(network,route):
    positions={'Alice':(0,0),'Relay1':(1,0.65),'Relay2':(1,-.65),'Bob':(2,0)}
    selected={frozenset(e) for e in zip(route,route[1:])}
    fig=go.Figure()
    for u,v in LINKS:
        data=network.graph[u][v]; bad=link_status(data)!='NORMAL'; active=frozenset((u,v)) in selected
        color=RED if bad else GREEN if active else '#64748b'
        x,y=positions[u]; x2,y2=positions[v]
        fig.add_trace(go.Scatter(x=[x,x2],y=[y,y2],mode='lines',line=dict(color=color,width=4 if active else 2.5,dash='dash' if bad else 'solid'),hoverinfo='skip',showlegend=False))
        fig.add_annotation(x=(x+x2)/2,y=(y+y2)/2+(0.10 if y+y2>0 else -.10),text=qber_text(data.get('qber')),showarrow=False,font=dict(color=color,size=17),bgcolor=BG)
    fig.add_trace(go.Scatter(x=[p[0] for p in positions.values()],y=[p[1] for p in positions.values()],mode='markers+text',text=[display_name(node) for node in positions],textposition='bottom center',marker=dict(size=44,color=SURFACE,line=dict(color=MUTED,width=1.5)),textfont=dict(color=TEXT,size=16),hoverinfo='skip',showlegend=False))
    figure_layout(fig,350); fig.update_xaxes(visible=False,range=[-.45,2.45]); fig.update_yaxes(visible=False,range=[-1.12,1]); return fig


def network_page():
    st.subheader('Network routing')
    left,right=st.columns([1,1.7],gap='large')
    with left:
        with st.form('network_form'):
            primary=st.slider('Primary link attack (%)',0,100,0,5)
            backup=st.slider('Backup link attack (%)',0,100,0,5)
            with st.expander('Other links and noise'):
                p2=st.slider(display_link('Relay1','Bob')+' (%)',0,100,0,5)
                b2=st.slider(display_link('Relay2','Bob')+' (%)',0,100,0,5)
                noise=st.slider('Channel noise (%)',0,25,0)
            submit=st.form_submit_button('Run simulation',type='primary',use_container_width=True)
        if submit:
            attacks={link:p/100 for link,p in zip(LINKS,[primary,p2,backup,b2])}
            with st.spinner('Measuring four links…'):
                start=time.perf_counter()
                st.session_state['network_result']=run_network(attacks,noise_rate=noise/100)
                st.session_state['network_time']=time.perf_counter()-start
    with right:
        result=st.session_state.get('network_result')
        if not result:
            st.caption('Run the simulation to measure each link.')
            return
        network,route,distance,rejected=result
        if route: st.markdown('**'+' → '.join(display_name(node) for node in route)+'**')
        else: st.error('Transmission blocked')
        a,b=st.columns(2); a.metric('Distance','—' if distance is None else f'{distance} km'); b.metric('Rejected links',f'{len(rejected)}/4')
        st.plotly_chart(network_figure(network,route),use_container_width=True,config={'displayModeBar':False})
        st.caption('Green: selected · Red: rejected · Grey: standby. Labels are measured QBER, not attack percentages.')
    with st.expander('Link measurements'):
        rows=[]
        for u,v in LINKS:
            d=network.graph[u][v]; rows.append({'Link':display_link(u,v),'Attack':f"{100*d.get('attack_rate',0):g}%",'Measured QBER':qber_text(d.get('qber')),'Samples':d.get('sample_size'),'Status':link_status(d)})
        st.dataframe(rows,hide_index=True,use_container_width=True)
        st.caption(f'Simulation + routing: {st.session_state["network_time"]:.2f} s')


def analytics_page():
    st.subheader('Experimental validation')
    history=get_history(st.session_state)
    if not history:
        st.info('No BB84 data yet. Send a message or run a batch in BB84. Your actual measured results will appear here automatically.')
        return
    st.caption('Shared BB84 history · actual measured data only · no automatic benchmark or generated data points.')
    measured=[r for r in history if r['qber'] is not None]
    a,b,c=st.columns(3); a.metric('BB84 runs',len(history)); b.metric('QBER observations',len(measured)); c.metric('Total tested bits',sum(r['sample'] for r in history))
    if measured:
        axis=st.radio('Graph view',['Run history','Interception intensity'],horizontal=True,key='analytics_axis')
        xkey='run' if axis=='Run history' else 'attack'
        fig=go.Figure()
        for label,rows,color,symbol in [('Short message · teaching',[r for r in measured if r['source']=='Build a message'],'#a78bfa','diamond'),('Batch · sampled',[r for r in measured if r['source']!='Build a message'],GREEN,'circle')]:
            if rows:
                fig.add_scatter(x=[r[xkey] for r in rows],y=[r['qber'] for r in rows],name=label,mode='markers',marker=dict(color=color,size=11,symbol=symbol),customdata=[[r['errors'],r['sample'],r['source'],r['run'],r['attack'],r['noise']] for r in rows],hovertemplate='Run %{customdata[3]}<br>%{customdata[2]}<br>Interception %{customdata[4]}% · noise %{customdata[5]}%<br>QBER %{y:.2f}%<br>Errors %{customdata[0]}/%{customdata[1]}<extra></extra>')
        fig.add_hline(y=QBER_THRESHOLD,line_dash='dash',line_color=RED,annotation_text='11% demo threshold',annotation_font_size=16)
        figure_layout(fig,365); fig.update_layout(margin=dict(l=45,r=25,t=30,b=80)); fig.update_xaxes(title='BB84 run number' if xkey=='run' else 'Configured interception (%)',dtick=(1 if len(history)<=20 else None) if xkey=='run' else 25); fig.update_yaxes(title='Measured QBER (%)',range=[0,max(30,max(r['qber'] for r in measured)+7)])
        st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False})
        st.caption('Each marker is one completed BB84 experiment. Short messages disclose all sifted bits for learning; batches sample half. Missing estimates are not plotted.')
    else:
        st.info('No QBER estimates yet. Single-photon demos and messages with no matching bases are recorded, but cannot provide a QBER estimate.')
    fig=go.Figure()
    fig.add_bar(x=[r['run'] for r in history],y=[r['sifted'] for r in history],name='Retained (sifted)',marker_color=BLUE)
    fig.add_bar(x=[r['run'] for r in history],y=[r['qubits']-r['sifted'] for r in history],name='Discarded',marker_color='#64748b')
    figure_layout(fig,290); fig.update_layout(barmode='stack',margin=dict(l=45,r=20,t=20,b=75)); fig.update_xaxes(title='BB84 run number',dtick=1 if len(history)<=20 else None); fig.update_yaxes(title='Photons')
    with st.expander('Sifting counts by run'):
        st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False})
    data=pd.DataFrame(history)
    st.download_button('Export BB84 data (CSV)',data.to_csv(index=False),'qnet-bb84-experiments.csv','text/csv')
    st.dataframe(data,hide_index=True,use_container_width=True)
    st.caption('History is kept in this browser session while switching tabs. Export CSV before restarting or refreshing. Network simulations are separate link experiments and are not included.')


st.title('Q-Net Guardian')
st.caption('BB84 / Quantum key distribution')
mode=st.radio('Feature',['BB84','Detection','Network','Analytics'],horizontal=True,label_visibility='collapsed',key='feature')
st.divider()
{'BB84':bb84_page,'Detection':detection_page,'Network':network_page,'Analytics':analytics_page}[mode]()
st.divider()
with st.expander('Simulation notes'):
    st.caption(f'Demonstration policy: reject QBER ≥ {QBER_THRESHOLD:g}% or fewer than {MIN_SAMPLE_SIZE} sampled bits. Background noise is modeled as independent bit flips. Trusted relays; no authenticated QKD, error correction or privacy amplification. Candidate bits are not secure keys.')
