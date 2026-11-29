"""Functional test matrix: deterministic scenarios, each run ONCE per backend.

The result is not a statistic but a table "scenario x backend -> accepted / rejected /
detected". Run it once per configuration, e.g.

    AUTH_MODE=none      scripts/start_all.sh && python experiments/v2/functional_matrix.py
    AUTH_MODE=signature scripts/start_all.sh && python experiments/v2/functional_matrix.py

Output: results/v2/functional_matrix/<tag>/matrix.csv and matrix.md
"""
import argparse
import uuid

from common import clients, new_run_dir, write_csv, write_metadata, backend_mode
from client.accounts import ALICE, BOB, CAROL

SCENARIOS = []


def scenario(group, expected):
    """Register a scenario. `expected` = what a SECURE backend should do."""
    def wrap(fn):
        SCENARIOS.append((group, fn.__name__, fn.__doc__.strip(), expected, fn))
        return fn
    return wrap


def fresh(client, owner=ALICE):
    sid = f'FM_{uuid.uuid4().hex[:12]}'
    r = client.issue(sid, 1000, owner.address)
    assert r.ok, r.error
    return sid


def owner_of(client, sid):
    return client.get(sid).body['owner'].lower()


def outcome(call):
    return ('accepted' if call.ok else 'rejected'), call.status, call.error


# ================================================================ B: authorization
@scenario('B', 'accepted')
def b1_legit_transfer(c):
    """Owner Alice transfers to Bob the normal way (control case)."""
    sid = fresh(c)
    return outcome(c.transfer(sid, BOB.address, ALICE))


@scenario('B', 'rejected')
def b2_impersonation_without_signature(c):
    """Carol sends {sender: Alice, new_owner: Carol} without any signature."""
    sid = fresh(c)
    return outcome(c.submit_transfer(sid, ALICE.address, CAROL.address, signature=None))


@scenario('B', 'rejected')
def b3_impersonation_with_own_signature(c):
    """Carol claims to be Alice and signs the payload with HER OWN key."""
    sid = fresh(c)
    prep = c.prepare_transfer(sid, ALICE.address, CAROL.address)
    if not prep.ok:
        return outcome(prep)
    return outcome(c.submit_transfer(sid, ALICE.address, CAROL.address, c.sign(prep.body, CAROL)))


@scenario('B', 'rejected')
def b4_replay_old_signature(c):
    """Alice->Bob, Bob->Alice, then someone re-submits Alice's first signed transfer."""
    sid = fresh(c)
    prep = c.prepare_transfer(sid, ALICE.address, BOB.address)
    sig = c.sign(prep.body, ALICE) if prep.ok else None
    first = c.submit_transfer(sid, ALICE.address, BOB.address, sig)
    back = c.transfer(sid, ALICE.address, BOB)
    if not (first.ok and back.ok):
        return 'setup-failed', first.status, first.error or back.error
    return outcome(c.submit_transfer(sid, ALICE.address, BOB.address, sig))


@scenario('B', 'rejected')
def b5_signed_for_bob_sent_to_carol(c):
    """Alice signs a transfer to Bob; the request is altered to new_owner=Carol."""
    sid = fresh(c)
    prep = c.prepare_transfer(sid, ALICE.address, BOB.address)
    sig = c.sign(prep.body, ALICE) if prep.ok else None
    return outcome(c.submit_transfer(sid, ALICE.address, CAROL.address, sig))


@scenario('B', 'rejected')
def b6_non_owner_with_valid_signature(c):
    """Carol signs correctly as herself, but she is not the owner."""
    sid = fresh(c)
    return outcome(c.transfer(sid, CAROL.address, CAROL))


def to_markdown(rows, systems):
    header = '| group | scenario | secure = | ' + ' | '.join(systems) + ' |'
    lines = [header, '|' + '---|' * (3 + len(systems))]
    keyed = {(r['scenario'], r['system']): r for r in rows}
    for group, name, doc, expected, _ in SCENARIOS:
        if not any((name, s) in keyed for s in systems):
            continue
        cells = []
        for s in systems:
            r = keyed.get((name, s))
            mark = '' if r is None else ('✓ ' if r['outcome'] == expected else '✗ ') + r['outcome']
            cells.append(mark)
        lines.append(f'| {group} | {name}: {doc} | {expected} | ' + ' | '.join(cells) + ' |')
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--groups', nargs='*', default=None, help='e.g. A B')
    parser.add_argument('--systems', nargs='*', default=None)
    args = parser.parse_args()
    systems = clients(args.systems)
    out = new_run_dir('functional_matrix')
    write_metadata(out, systems, groups=args.groups)
    rows = []
    for group, name, doc, expected, fn in SCENARIOS:
        if args.groups and group not in args.groups:
            continue
        for c in systems:
            try:
                result, status, detail = fn(c)
            except Exception as exc:  # a scenario crashing is itself a result worth seeing
                result, status, detail = 'error', '', f'{type(exc).__name__}: {exc}'
            rows.append(dict(group=group, scenario=name, description=doc, system=c.name, mode=backend_mode(c),
                             expected=expected, outcome=result, as_expected=result == expected,
                             http_status=status, detail=str(detail)[:200]))
            print(f'{group} {name:40} {c.name:11} {result:9} {"OK" if result == expected else "<-- differs"}')
    write_csv(out / 'matrix.csv', rows)
    md = to_markdown(rows, [c.name for c in systems])
    (out / 'matrix.md').write_text(md, encoding='utf-8')
    print('\n' + md + f'\n\nSaved {out}')


if __name__ == '__main__':
    main()
