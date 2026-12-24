import pathlib,argparse,json
ap=argparse.ArgumentParser();ap.add_argument('--package',required=True);ap.add_argument('--run',required=True);a=ap.parse_args()
P=pathlib.Path(a.package);D=pathlib.Path(a.run)
ref=json.loads((P/'evidence/historical_fingerprints.json').read_text())
now=json.loads((D/'summary.json').read_text());ag=json.loads((D/'AGGREGATE.json').read_text())
def logical(r):
    q={}
    for k,v in r['output_fingerprints'].items():
        if 'canonical_without_seconds' in v:q[k]={'kind':'record_canonical_without_seconds','sha256':v['canonical_without_seconds']}
        elif 'ordered_members' in v:q[k]={'kind':'NPZ_ordered_members','members':[{'name':n,'sha256':h} for n,h in v['ordered_members'].items()]}
        else:q[k]={'kind':'bytes','sha256':v['raw_sha']}
    return q
assert [p['row']['tag'] for p in now['panels']]==[p['tag'] for p in ref['panels']]==[p['tag'] for p in ag]
assert len(now['panels'])==3
historical=True
for p,o,g in zip(now['panels'],ref['panels'],ag):
    assert p['complete'] and [(r['rep'],r['arm']) for r in p['runs']]==[(0,'late'),(0,'early'),(1,'early'),(1,'late')]
    assert g['trace_graph_count_per_roster']==12 and g['complete_layout_count_per_roster']==6 and g['complete_layout_runs']==24
    x=logical(p['runs'][0]);assert all(logical(r)==x for r in p['runs']),('current matched output mismatch',o['tag'])
    y=o['fingerprints'];diff=[k for k in sorted(set(x)|set(y)) if x.get(k)!=y.get(k)]
    if diff:historical=False
    print(o['tag'],'matched-current exact',True,'historical exact',not diff,'mismatches',len(diff),diff[:8])
print('All current paired logical outputs exact; historical parity:',historical)
if not historical:raise SystemExit(3)
