import argparse,pathlib,json,hashlib,copy,os
os.umask(0o077)
ap=argparse.ArgumentParser(description='Prepare fresh fixture run; no download. Reviewer must supply authorized source+axis bytes and actual built binaries.')
ap.add_argument('--package',required=True);ap.add_argument('--assets',required=True);ap.add_argument('--build',required=True);ap.add_argument('--new-run',required=True);ap.add_argument('--mode',required=True,choices=['strict-historical-binaries','new-rebuild'])
a=ap.parse_args();P=pathlib.Path(a.package).resolve(strict=True);A=pathlib.Path(a.assets).resolve(strict=True);B=pathlib.Path(a.build).resolve(strict=True);R=pathlib.Path(a.new_run).resolve()
assert all(p!=P and P not in p.parents for p in (A,B,R))
assert R!=A and A not in R.parents and R!=B and B not in R.parents
H=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def rel(s,prefix):
    q=pathlib.PurePosixPath(s);assert not q.is_absolute() and '..' not in q.parts and q.parts[0]==prefix
    return pathlib.Path(*q.parts[1:])
# Verify package manifest exact. No auto-acquisition.
man=P/'MANIFEST.sha256'; expected=set()
for line in man.read_text().splitlines():
    h,k=line.split('  ',1);q=pathlib.PurePosixPath(k);assert not q.is_absolute() and '..' not in q.parts;assert k not in expected and H(P/k)==h;expected.add(k)
assert {str(p.relative_to(P)) for p in P.rglob('*') if p.is_file()}==expected|{'MANIFEST.sha256'}
F0=json.loads((P/'fixture/fixture_reference.json').read_text());F=copy.deepcopy(F0)
M=json.loads((B/'BUILD_MANIFEST.json').read_text());assert M['schema']=='review build manifest v1' and M['source_manifest_SHA']==H(man) and M['build_script_SHA']==H(P/'tools/build.sh')
assert set(M['binary_files'])==set(F['binaries'])
for k,b in F['binaries'].items():
    x=M['binary_files'][k];assert x['file']==k and x['historical_sha256']==F0['binaries'][k]['sha256']
    p=(B/k).resolve(strict=True);assert p.is_file() and os.access(p,os.X_OK) and H(p)==x['sha256']
    if a.mode=='strict-historical-binaries':assert x['sha256']==F0['binaries'][k]['sha256']
    b['path']=str(p);b['sha256']=x['sha256']
for r in F['roster']:
    for s in r['source']:
        p=(A/rel(s['file'],'assets')).resolve(strict=True)
        assert p.is_file() and p.stat().st_size==s['bytes'] and H(p)==s['sha256'];s['file']=str(p)
    for k in ('axis','layout_axis'):
        p=(A/rel(r[k],'assets')).resolve(strict=True);assert p.is_file() and H(p)==r[k+'_sha'];r[k]=str(p)
R.mkdir(mode=0o700,exist_ok=False)
for n in ('workflow.py','aggregate.py','early_plan.json','late_plan.json'):
    with (R/n).open('xb') as f:f.write((P/'fixture'/n).read_bytes())
with (R/'frozen.json').open('x') as f:json.dump(F,f,indent=2)
with (R/'prepare_receipt.json').open('x') as f:json.dump({'mode':a.mode,'fixture_reference_SHA':H(P/'fixture/fixture_reference.json'),'historical_ledger_SHA':H(P/'evidence/historical_fingerprints.json'),'build_manifest_SHA':H(B/'BUILD_MANIFEST.json'),'derived_frozen_SHA':H(R/'frozen.json'),'historical_binaries_equal':all(F['binaries'][k]['sha256']==F0['binaries'][k]['sha256'] for k in F['binaries']),'authorized_axis_bytes_and_source_verified':True},f,indent=2)
print('New local run prepared:',R)
