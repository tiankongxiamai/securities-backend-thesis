"""Small operator/demo UI for the three backends.

    streamlit run ui/app.py

It only talks to the FastAPI backends through client/sdk.py, exactly like the experiments.
"""
import subprocess
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from client.sdk import BackendClient, SYSTEMS          # noqa: E402
from client.accounts import account                   # noqa: E402

NAMES = ['Alice (issuer)', 'Bob', 'Carol', 'Dave', 'Erin', 'Frank', 'Grace', 'Heidi', 'Ivan', 'Judy']
PEOPLE = {name: account(i) for i, name in enumerate(NAMES)}
ADDRESS_TO_NAME = {acc.address.lower(): name.split(' ')[0] for name, acc in PEOPLE.items()}


def who(address):
    if not isinstance(address, str):
        return ''
    return ADDRESS_TO_NAME.get(address.lower(), address)


def show(call):
    """Display one API result."""
    if call.ok:
        st.success(f'HTTP {call.status} · {call.ms:.1f} ms')
        st.json(call.body)
    else:
        st.error(f'HTTP {call.status} · {call.error}')


st.set_page_config(page_title='Securities backends', layout='wide')
st.title('Securities ownership & transfer: SQLite · PostgreSQL · EVM')

# ------------------------------------------------------------------ sidebar: backend + status
with st.sidebar:
    system = st.radio('Backend', list(SYSTEMS), format_func=str.capitalize)
    client = BackendClient(system)
    health = client.health()
    if health.ok:
        h = health.body
        st.caption(f"{SYSTEMS[system]}")
        st.write(f"**auth:** {h.get('auth_mode')}  \n**audit:** {h.get('audit_mode')}  \n"
                 f"**pg locking:** {h.get('pg_locking')}  \n**tamper:** {h.get('tamper_enabled')}  \n"
                 f"**faults:** {h.get('faults_enabled')}")
    else:
        st.error(f'{system} not reachable – run scripts/start_all.sh')
        st.stop()
    st.caption('Modes are set when the backends start, e.g.\n`AUTH_MODE=none scripts/start_all.sh`')

tab_sec, tab_audit, tab_dvp, tab_exp = st.tabs(['Securities', 'Attacks & audit', 'DvP settlement', 'Experiments'])

# ------------------------------------------------------------------ 1. normal workflow
with tab_sec:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader('Issue')
        sid = st.text_input('Security ID (ISIN)', 'DE000TEST0001', key='issue_sid')
        nominal = st.number_input('Nominal value', min_value=0, value=1000)
        owner = st.selectbox('Initial owner', NAMES, index=0, key='issue_owner')
        if st.button('Issue security'):
            show(client.issue(sid, int(nominal), PEOPLE[owner].address))
        st.subheader('Transfer (signed by the sender)')
        t_sid = st.text_input('Security ID', 'DE000TEST0001', key='t_sid')
        sender = st.selectbox('Sender (signs with own key)', NAMES, index=0, key='t_from')
        receiver = st.selectbox('New owner', NAMES, index=1, key='t_to')
        if st.button('Transfer'):
            show(client.transfer(t_sid, PEOPLE[receiver].address, PEOPLE[sender]))
    with c2:
        st.subheader('Read & history')
        r_sid = st.text_input('Security ID', 'DE000TEST0001', key='r_sid')
        if st.button('Read current state'):
            res = client.get(r_sid)
            show(res)
            if res.ok:
                st.info(f"Owner: **{who(res.body['owner'])}**")
        if st.button('Show history'):
            res = client.history(r_sid)
            if res.ok:
                df = pd.DataFrame(res.body)
                for col in ('from_owner', 'to_owner'):
                    df[col] = df[col].map(who)
                st.dataframe(df[[c for c in ('seq', 'event_type', 'from_owner', 'to_owner', 'price', 'tx_hash', 'hash')
                                 if c in df.columns]], width='stretch')
            else:
                show(res)

# ------------------------------------------------------------------ 2. attacks + audit
with tab_audit:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader('Impersonation attempt')
        st.caption('Carol sends a transfer that claims to come from the owner, without the owner\'s key.')
        a_sid = st.text_input('Security ID', 'DE000TEST0001', key='a_sid')
        victim = st.selectbox('Claimed sender (victim)', NAMES, index=0, key='victim')
        if st.button('Carol: forge transfer to herself'):
            show(client.submit_transfer(a_sid, PEOPLE[victim].address, PEOPLE['Carol'].address, signature=None))

        st.subheader('Operator tampering')
        kinds = ['state', 'rollback', 'forge_transfer'] if system == 'blockchain' else \
                ['state', 'history', 'rewrite_redirect', 'rewrite_erase', 'forge_transfer']
        kind = st.selectbox('Tamper kind', kinds)
        fake = st.selectbox('Fake owner', NAMES, index=2, key='fake')
        if st.button('Tamper (operator)'):
            show(client.tamper(a_sid, kind, PEOPLE[fake].address))
    with c2:
        st.subheader('Auditor')
        if st.button('Save checkpoint (head)'):
            res = client.head()
            if res.ok:
                st.session_state[f'checkpoint_{system}'] = res.body
            show(res)
        cp = st.session_state.get(f'checkpoint_{system}')
        st.caption(f'Saved checkpoint: {cp}' if cp else 'No checkpoint saved yet')
        use_cp = st.checkbox('Verify against saved checkpoint', value=bool(cp))
        if st.button('Run full audit'):
            res = client.verify(cp if (use_cp and cp) else None)
            if res.ok:
                b = res.body
                (st.success if b['ok'] else st.error)(
                    f"{'No problems' if b['ok'] else str(len(b['problems'])) + ' problem(s)'} · "
                    f"{b['events_checked']} events · server {b['server_ms']} ms")
                if b['problems']:
                    st.dataframe(pd.DataFrame(b['problems']), width='stretch')
            else:
                show(res)

# ------------------------------------------------------------------ 3. DvP
with tab_dvp:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader('Cash')
        m_who = st.selectbox('Account', NAMES, index=1, key='m_who')
        amount = st.number_input('Amount to mint', min_value=1, value=500)
        if st.button('Mint cash (issuer)'):
            show(client.mint(PEOPLE[m_who].address, int(amount)))
        if st.button('Show balances'):
            st.dataframe(pd.DataFrame([{'account': n, 'balance': client.cash_balance(a.address).body.get('balance')}
                                       for n, a in list(PEOPLE.items())[:5]]), width='stretch')
    with c2:
        st.subheader('Delivery versus payment')
        d_sid = st.text_input('Security ID', 'DE000TEST0001', key='d_sid')
        seller = st.selectbox('Seller (current owner)', NAMES, index=0, key='seller')
        buyer = st.selectbox('Buyer', NAMES, index=1, key='buyer')
        price = st.number_input('Price', min_value=1, value=300)
        if st.button('1. Seller offers'):
            show(client.offer(d_sid, PEOPLE[buyer].address, int(price), PEOPLE[seller]))
        crash = st.checkbox('Inject crash during settlement (ENABLE_FAULTS=1)')
        if st.button('2. Buyer accepts'):
            show(client.accept(d_sid, PEOPLE[buyer], inject_fault=crash))

# ------------------------------------------------------------------ 4. experiments
with tab_exp:
    st.caption('Runs the scripts in experiments/v2 against ALL running backends. Results land in results/v2/.')
    exp = st.selectbox('Experiment', ['baseline', 'functional_matrix', 'concurrency', 'audit_scaling', 'dvp'])
    defaults = {'baseline': '--runs 30', 'functional_matrix': '', 'concurrency': '--workers 1 8 --group 1 4 --securities 20 --repeats 1',
                'audit_scaling': '--sizes 50 200 --repeats 5', 'dvp': '--trials 30 --crash 0.1 --race 0.3'}
    params = st.text_input('Arguments', defaults[exp])
    if st.button('Run experiment'):
        with st.spinner('running ...'):
            proc = subprocess.run([sys.executable, str(ROOT / 'experiments' / 'v2' / f'{exp}.py'), *params.split()],
                                  capture_output=True, text=True, cwd=ROOT)
        st.code(proc.stdout[-4000:] + proc.stderr[-2000:])
        runs = sorted((ROOT / 'results' / 'v2' / exp).glob('*'))
        if runs:
            latest = runs[-1]
            if (latest / 'matrix.md').exists():
                st.markdown((latest / 'matrix.md').read_text())
            elif (latest / 'raw.csv').exists():
                df = pd.read_csv(latest / 'raw.csv')
                ok = df[df['success'] == True]  # noqa: E712
                if 'latency_ms' in ok and not ok.empty:
                    keys = [k for k in ('operation', 'workers', 'group', 'target_size') if k in ok.columns]
                    table = ok.groupby(['system'] + keys)['latency_ms'].median().unstack('system')
                    st.write('Median latency (ms) of successful operations')
                    st.dataframe(table, width='stretch')
                    st.bar_chart(table)
                if 'outcome' in df:
                    st.dataframe(df.groupby(['system', 'outcome']).size().unstack(fill_value=0))
