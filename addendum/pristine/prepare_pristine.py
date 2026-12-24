"""Verify the frozen public fixture plus independently built pristine trace; prepare all three panels once."""
import argparse, hashlib, json, os, pathlib, shutil, subprocess, sys
from build_stock import verify_base, H, STOCK_SHA, BASE_MANIFEST, command

BASELINE='Six independent pristine trace invocations per native unit, one per configuration; both arms then identical exact accelerated stitch and stock layout.'
SCOPE='Fixed three-panel local CPU six-configuration sweep; not an untouched whole upstream pipeline, not single-config or full-scroll performance.'

def main():
    os.umask(0o077)
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ('package','assets','build','stock-build','new-run'):ap.add_argument('--'+n,required=True)
    ap.add_argument('--mode',choices=('strict-historical-binaries','new-rebuild'),required=True)
    ap.add_argument('--dry-run',action='store_true')
    a=ap.parse_args()
    p=pathlib.Path(a.package).resolve(strict=True); verify_base(p)
    sb=pathlib.Path(a.stock_build).resolve(strict=True)
    assets=pathlib.Path(a.assets).resolve(strict=True)
    build=pathlib.Path(a.build).resolve(strict=True)
    r=pathlib.Path(a.new_run).resolve()
    add=pathlib.Path(__file__).resolve().parent
    assert not r.exists() and all(r!=x and x not in r.parents for x in (p,assets,build,sb,add))
    m=json.loads((sb/'STOCK_BUILD_MANIFEST.json').read_text())
    assert m['schema']=='pristine stock rebuild v1' and m['base_manifest_sha256']==BASE_MANIFEST and m['historical_binary_sha256']==STOCK_SHA
    binary=sb/'stock_trace'; assert binary.is_file() and os.access(binary,os.X_OK) and H(binary)==m['binary_sha256']
    assert H(sb/'build.log')==m['build_log_sha256']
    inc=pathlib.Path(m['command'][6][2:]); assert m['command']==command(p,inc,binary)
    assert m['source_sha256']=={str(x.relative_to(p/'src')):H(x) for x in sorted((p/'src').rglob('*')) if x.is_file()}
    if a.mode=='strict-historical-binaries':assert H(binary)==STOCK_SHA
    cmd=[sys.executable,'-B',str(p/'tools/prepare_fixture.py'),'--package',str(p),'--assets',str(assets),'--build',str(build),'--new-run',str(r),'--mode',a.mode]
    if a.dry_run:
        print('Stock manifest and base source verified; base fixture prepare not invoked.'); print(json.dumps(cmd));return
    subprocess.run(cmd,check=True)
    f=json.loads((r/'frozen.json').read_text())
    assert f['repetitions']==2 and len(f['roster'])==3 and len(f['groups'])==3 and all(len(g['branches'])==2 for g in f['groups'])
    # Actual experimental order: held panel first, then two remaining frozen panels.
    order=['841_b','125_z8736_w080','125_z9344_w080']
    assert {x['tag'] for x in f['roster']}==set(order)
    f['roster']=sorted(f['roster'],key=lambda x:order.index(x['tag']))
    f['baseline']=BASELINE; f['scope']=SCOPE
    f['candidate']='One staged early/late nested trace per native unit, all six configs; then identical exact accelerated stitch and stock layout per configuration.'
    f['binaries']['stock']={'path':str(binary),'sha256':H(binary)}
    f['comparison_id']='pristine-trace-six-config-v1'
    f['run_order']=[[0,'stock'],[0,'early'],[1,'early'],[1,'stock']]
    frozen=r/'frozen.json'
    shutil.copyfile(frozen,r/'base_frozen.json')
    frozen.write_text(json.dumps(f,indent=2)+'\n')
    for n in ('pristine_workflow.py','run_pristine.py','verify_pristine.py'):
        shutil.copyfile(add/n,r/n)
    # Copy only the existing public hash ledger, never source/raw payloads.
    ledger=p/'evidence/historical_fingerprints.json';shutil.copyfile(ledger,r/'historical_fingerprints.json')
    rec={'schema':'pristine prepare v1','mode':a.mode,'base_prepare_receipt_sha256':H(r/'prepare_receipt.json'),
         'base_frozen_sha256':H(r/'base_frozen.json'),'pristine_frozen_sha256':H(frozen),
         'stock_build_manifest_sha256':H(sb/'STOCK_BUILD_MANIFEST.json'),'historical_ledger_sha256':H(ledger),
         'harness_sha256':{n:H(r/n) for n in ('pristine_workflow.py','run_pristine.py','verify_pristine.py','early_plan.json')}}
    (r/'PRISTINE_PREPARE_RECEIPT.json').write_text(json.dumps(rec,indent=2)+'\n')
    print('Prepared separate pristine comparator:',r)

if __name__=='__main__':main()
