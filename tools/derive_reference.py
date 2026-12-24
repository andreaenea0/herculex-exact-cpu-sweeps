import argparse, hashlib, json, pathlib, zipfile, copy
PROOF_SHA='a62e5305e55ed0f2ee7e477c5068471d30774ab62df94984cc7698638f1be7f3'
FROZEN_SHA='790e012bd00d1a2b9b7adecca6a3bc176e087044aa88c333b61526b45d0fa544'
SUMMARY_SHA='b9cfdc3710f7df0d508a8bb36a7e39557a8d92dbc488d8f0805a03ea886dde0b'
AGG_SHA='95f6a0799dd71abcfdf9439b02e1910dc1a810fdfe082d0074f3902b92a51f39'
def H(b):return hashlib.sha256(b).hexdigest()
def E(x):return (json.dumps(x,indent=2,sort_keys=True,ensure_ascii=True)+'\n').encode()
def hexok(s):
    assert isinstance(s,str) and len(s)==64 and all(c in '0123456789abcdef' for c in s);return s
def relok(k):
    p=pathlib.PurePosixPath(k);assert not p.is_absolute() and '..' not in p.parts and '\\' not in k and p.as_posix()==k and k not in ('','.');return k
def logical(r):
    out={}
    for k,v in r['output_fingerprints'].items():
        relok(k)
        if 'canonical_without_seconds' in v:
            out[k]={'kind':'record_canonical_without_seconds','sha256':hexok(v['canonical_without_seconds'])}
        elif 'ordered_members' in v:
            out[k]={'kind':'NPZ_ordered_members','members':[{'name':relok(n),'sha256':hexok(h)} for n,h in v['ordered_members'].items()]}
        else:out[k]={'kind':'bytes','sha256':hexok(v['raw_sha'])}
    return out
def derive(proof):
    proof=pathlib.Path(proof)
    assert H(proof.read_bytes())==PROOF_SHA
    with zipfile.ZipFile(proof) as z:
        assert z.testzip() is None
        fb=z.read('frozen.json');sb=z.read('summary.json');ab=z.read('AGGREGATE.json')
    assert H(fb)==FROZEN_SHA and H(sb)==SUMMARY_SHA and H(ab)==AGG_SHA
    F=json.loads(fb);S=json.loads(sb);A=json.loads(ab)
    assert F==S['frozen'] and F['repetitions']==2
    tags=['125_z8736_w080','841_b','125_z9344_w080']
    assert [r['tag'] for r in F['roster']]==tags==[p['row']['tag'] for p in S['panels']]==[a['tag'] for a in A]
    assert set(F['binaries'])=={'late','early','stitch','layout','runner'}
    Q={k:copy.deepcopy(F[k]) for k in ('groups','repetitions','baseline','candidate','trace_options','layout_options','stitch_bridge','scope')}
    Q['binaries']={k:{'path':'bin/'+k,'sha256':hexok(v['sha256'])} for k,v in F['binaries'].items()}
    Q['roster']=[]
    for r in F['roster']:
        t={k:copy.deepcopy(r[k]) for k in ('tag','scope','site','sample','scan','voxel','minnodes','native_origin_zyx','windows','axis_sha','layout_axis_sha')}
        t['source']=[]
        for s in r['source']:
            h=hexok(s['sha256'])
            prefix='https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/'+r['sample']+'/representations/predictions/surfaces/'+r['scan']+'-surface-20260413222639-surface-m7-L0-th0.2.zarr/0/'
            assert s['url'].startswith(prefix) and len(s['url'][len(prefix):].split('/'))==3 and all(x.isdigit() for x in s['url'][len(prefix):].split('/'))
            t['source'].append({'file':'assets/source/'+h+'.blosc','url':s['url'],'bytes':int(s['bytes']),'sha256':h})
        for k in ('axis','layout_axis'):t[k]='assets/axis/'+hexok(r[k+'_sha'])+'.json'
        t['unit_receipts']=[{k:copy.deepcopy(u[k]) for k in ('unit','box_zyx','source_native_sha256')} for u in r['unit_receipts']]
        assert len(t['unit_receipts'])==2
        Q['roster'].append(t)
    R={'schema':'historical logical fingerprint ledger v1','proof_SHA':PROOF_SHA,'original_frozen_SHA':FROZEN_SHA,'original_summary_SHA':SUMMARY_SHA,'panels':[]}
    expected=[(0,'late'),(0,'early'),(1,'early'),(1,'late')]
    for p in S['panels']:
        assert p['complete'] and [(r['rep'],r['arm']) for r in p['runs']]==expected
        out=logical(p['runs'][0]);assert all(logical(r)==out for r in p['runs'])
        assert sum(k.startswith('trace/') and k.endswith('/graph/surfels.bin') for k in out)==12
        assert sum(k.startswith('variants/') and k.endswith('/layout/scroll_layout.json') for k in out)==6
        assert sum(k.startswith('variants/') and k.endswith('/pieces/mappings.txt') for k in out)==6
        R['panels'].append({'tag':p['row']['tag'],'historical_runs_with_exact_parity':4,'logical_files_per_run':len(out),'fingerprints':out})
    return Q,R,A
if __name__=='__main__':
    ap=argparse.ArgumentParser(description='Regenerate sanitized fixture reference and logical fingerprint ledger from an independently authorized exact historical proof archive; no download.')
    ap.add_argument('--proof',required=True);ap.add_argument('--new-out-dir',required=True);a=ap.parse_args()
    Q,R,_=derive(a.proof);p=pathlib.Path(a.new_out_dir);p.mkdir(mode=0o700,exist_ok=False)
    for name,obj in [('fixture_reference.json',Q),('historical_fingerprints.json',R)]:
        with (p/name).open('xb') as f:f.write(E(obj))
