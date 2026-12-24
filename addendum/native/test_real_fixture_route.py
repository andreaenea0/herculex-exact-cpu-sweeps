"""One real frozen local PH125 fixture through exact native route; no planner mask or benchmark timing.
Inputs are existing authorized local archives only. Native path resolver is stubbed to avoid a new build.
"""
import argparse,ctypes,ctypes.util,hashlib,json,os,pathlib,shutil,subprocess,tarfile
import numpy as np
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def put(p,x):
    p.write_text(json.dumps(x,indent=2)+'\n')

def snapshot(p):
    return {str(f.relative_to(p)):sha(f) for f in p.rglob('*') if f.is_file()}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('benchmark-root','archived-real','upstream','upstream-tgz','new-test'):
        ap.add_argument('--'+k,type=P,required=True)
    a=ap.parse_args();b=a.benchmark_root.resolve(strict=True);arch=a.archived_real.resolve(strict=True)
    upstream=a.upstream.resolve(strict=True);tarpath=a.upstream_tgz.resolve(strict=True)
    root=a.new_test.resolve();root.mkdir(mode=0o700,exist_ok=False)
    variant=P(__file__).resolve().parent
    original=b/'pristine_trace_125_z8736_w080'
    frozen=json.loads((original/'frozen.json').read_text())
    row=frozen['roster'][0];assert row['tag']=='125_z8736_w080' and len(row['source'])==1
    old=json.loads((arch/'RECEIPT.json').read_text())
    assert old['trace_min_nodes']==48 and old['source']['sha256']==row['source'][0]['sha256']
    raw=P(row['source'][0]['file']);rawbytes=raw.read_bytes()
    assert H(rawbytes)==row['source'][0]['sha256']==old['source']['sha256']
    assert len(rawbytes)==row['source'][0]['bytes']
    # Independently reproduce native M7 bytes from the archived compressed real block;
    # then compare both existing local NPY slabs, without writing new source data.
    lib=ctypes.CDLL(ctypes.util.find_library('blosc'));lib.blosc_decompress.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t];lib.blosc_decompress.restype=ctypes.c_int
    vol=np.empty((192,192,192),np.uint8)
    assert lib.blosc_decompress(rawbytes,vol.ctypes.data,vol.nbytes)==vol.nbytes
    assert np.all((vol==0)|(vol==255))
    units=json.loads((arch/'work/units_plan.json').read_text())
    names=[u['name'] for u in units];assert len(names)==2
    slabs=arch/'slabs';native={};npys={}
    for i,((lo,hi),u) in enumerate(zip(row['windows'],units,strict=True)):
        n=u['name'];slab=slabs/(n+'.npy');arr=np.load(slab,mmap_mode='r',allow_pickle=False)
        assert tuple(u[k+'0'] for k in 'zyx')==(row['native_origin_zyx'][0]+lo,*row['native_origin_zyx'][1:])
        assert tuple(u[k+'1'] for k in 'zyx')==(row['native_origin_zyx'][0]+hi,row['native_origin_zyx'][1]+192,row['native_origin_zyx'][2]+192)
        assert arr.dtype==np.uint8 and arr.flags.c_contiguous and np.array_equal(arr,vol[lo:hi])
        native[n]=H(arr.tobytes());npys[n]=sha(slab)
        assert native[n]==row['unit_receipts'][i]['source_native_sha256']==old['frozen_native_sha256'][i]
        assert npys[n]==old['npy_sha256'][i]
    del vol
    axis=P(row['axis']);assert sha(axis)==row['axis_sha']==sha(arch/'work/axis.json')
    plan=b/'source/fixture/early_plan.json';assert json.loads(plan.read_text())==frozen['groups']
    early=P(frozen['binaries']['early']['path']);stock=P(frozen['binaries']['stock']['path'])
    assert sha(early)==frozen['binaries']['early']['sha256']==old['early_sha256']
    assert sha(stock)==frozen['binaries']['stock']['sha256']==old['old_trace_binary_sha256']
    # An explicitly experimental local work copy: exact original axis, fixture unit boxes,
    # scan settings and source URL. DO NOT create any papyrus mask, actual stock output, or fake stock signature.
    library=root/'library';outputs=root/'outputs';work=library/'cache/unroll/PHerc0125-LOCAL-FIXTURE'
    work.mkdir(parents=True)
    runs=outputs/'stock-runs-sentinel'
    (runs/'pieces').mkdir(parents=True)
    (runs/'pieces'/'SENTINEL.txt').write_text('Synthetic isolation sentinel, not a stock scientific result.\n')
    shutil.copyfile(axis,work/'axis.json')
    shutil.copyfile(arch/'work/units_plan.json',work/'units_plan.json')
    cfg=json.loads((arch/'work/scan.json').read_text())
    assert cfg=={'scroll':row['sample'],'scan':row['scan'],'curl':1,'voxel_um':float(row['voxel'])}
    cfg['m7_url']=row['source'][0]['url'].rsplit('/',3)[0]
    cfg['scope']='EXPERIMENTAL_UNMASKED_FROZEN_LOCAL_FIXTURE_NOT_AN_OFFICIAL_STOCK_PLAN'
    put(work/'scan.json',cfg)
    for sub in ('units','graphs'):
        (work/sub/'SENTINEL').mkdir(parents=True)
        (work/sub/'SENTINEL'/'SENTINEL.txt').write_text('Synthetic path sentinel only; not a stock cache item or prediction.\n')
    assert not (work/'papyrus_mask_L4.npz').exists()
    fixture=root/'fixture_receipt.json'
    fixed={'scope':'experimental_unmasked_frozen_local_fixture','panel_tag':row['tag'],'min_nodes':48,'selected':names,
           'scan_sha256':sha(work/'scan.json'),'units_plan_sha256':sha(work/'units_plan.json'),'axis_sha256':sha(work/'axis.json'),
           'sweep_plan_sha256':sha(plan),'early_sha256':sha(early),'source_block_sha256':sha(raw),
           'source_block_bytes':len(rawbytes),'native_sha256':native,'slab_sha256':npys,
           'limitations':'No official planner mask. Archived local slabs independently decode exactly from frozen M7 source. Not a complete stock planned or masked unit workflow.'}
    put(fixture,fixed)
    # Exact upstream shell entry points; only path resolution uses a tiny local stub.
    checkout=root/'checkout';(checkout/'unroll/winding').mkdir(parents=True);(checkout/'runtime/bin').mkdir(parents=True)
    assert sha(tarpath)=='9f6e411ca96924d5f28573c317438c5d0125c98543cd17b626681dfcc7708f30'
    with tarfile.open(tarpath,'r:gz') as t:
        runsh=t.extractfile('herculex-c1fe85f73371fb6f9c4eab254bbe1e91dc6d7f5b/run.sh').read()
    (checkout/'run.sh').write_bytes(runsh);(checkout/'run.sh').chmod(0o700)
    for name in ('unwrap.sh','pipeline.sh'):
        shutil.copyfile(upstream/name,checkout/'unroll'/name);(checkout/'unroll'/name).chmod(0o700)
    assert sha(checkout/'unroll/pipeline.sh')=='3b4a1ec367ab888ac15ce3d62e1005a0dca87f49d1660db93b21806b56a0a7aa'
    with (variant/'pipeline_trace_sweep.patch').open('rb') as f:
        subprocess.run(['patch','-p1','--batch','--forward'],cwd=checkout,stdin=f,check=True)
    for name in ('sweep_dispatch.py','sweep_units.py'):
        shutil.copyfile(variant/name,checkout/'unroll'/name)
    shutil.copyfile(stock,checkout/'runtime/bin/unroll-trace');(checkout/'runtime/bin/unroll-trace').chmod(0o700)
    path_stub=root/'path_resolver_stub'
    path_stub.write_text('#!/bin/sh\n[ "$1" = paths ] || exit 97\nprintf "%s\\n" "$2" >> "$TEST_PATH_EVENTS"\ncase "$2" in library) printf "%s\\n" "$TEST_LIBRARY";; outputs) printf "%s\\n" "$TEST_OUTPUTS";; *) exit 98;; esac\n')
    path_stub.chmod(0o700)
    events=root/'path_events.txt';events.touch()
    env={**os.environ,'HERCULEX_NATIVE_BIN':str(path_stub),'TEST_PATH_EVENTS':str(events),'TEST_LIBRARY':str(library),
         'TEST_OUTPUTS':str(outputs),'UNROLL_WORK':str(work),'UNROLL_RUNS':str(runs),'UNROLL_MODE':'m7',
         'UNROLL_M7_SOURCE':'published','UNROLL_TRACE_IO':'file','OMP_NUM_THREADS':'1','OMP_DYNAMIC':'false','OPENBLAS_NUM_THREADS':'1'}
    for k in ('UNROLL_SET','UNROLL_ANCHOR','UNROLL_TRACE_ARGS'):env.pop(k,None)
    sentinel={k:snapshot(v) for k,v in [('work',work),('stock-runs',runs),('stock-runtime',checkout/'runtime'),('archived-slabs',slabs)]}
    out=work.parent/(work.name+'-sweep-real-proof')
    def invoke(dest,receipt,label,expected):
        cmd=[str(checkout/'run.sh'),'unroll','--mode','m7',cfg['scroll'],cfg['scan'],'trace','--sweep',
             '--slabs',str(slabs),'--early',str(early),'--plan',str(plan),'--new-out',str(dest)]
        if receipt is not None:cmd+=['--experimental-fixture-receipt',str(receipt)]
        cmd+=names
        log=root/(label+'.log')
        with log.open('wb') as f:
            q=subprocess.run(cmd,cwd=checkout,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=240)
        assert (q.returncode==0)==expected,(label,q.returncode,log.read_text()[-2000:])
        return sha(log)
    # Normal mode without planner mask must fail, as must a false fixture receipt.
    no_mask=work.parent/(work.name+'-sweep-no-mask')
    reject_normal=invoke(no_mask,None,'normal-maskless-rejected',False);assert not no_mask.exists()
    tampered=root/'tampered_fixture.json';bad=dict(fixed);bad['axis_sha256']='0'*64;put(tampered,bad)
    wrong=work.parent/(work.name+'-sweep-wrong-receipt')
    reject_receipt=invoke(wrong,tampered,'bad-fixture-rejected',False);assert not wrong.exists()
    actual_log=invoke(out,fixture,'actual-native-experimental-fixture',True)
    completion=json.loads((out/'COMPLETE.json').read_text())
    router=json.loads((out/'PIPELINE_SWEEP_COMPLETE.json').read_text())
    assert router['scope'].startswith('experimental unmasked frozen fixture') and router['trace_min_nodes']==48 and router['planner_mask_present'] is False
    assert len(completion['variants'])==6 and completion['selected']==names
    assert len(completion['jobs'])==2 and all(j[j.index('--min-nodes')+1]=='48' for j in completion['jobs'])
    assert router['sidecar_complete_sha256']==sha(out/'COMPLETE.json') and router['experimental_fixture_sha256']==sha(fixture)
    ledger=json.loads((b/'source/evidence/historical_fingerprints.json').read_text())
    hist=next(p['fingerprints'] for p in ledger['panels'] if p['tag']==row['tag'])
    rows=[]
    for v in completion['variants']:
        gi,bi=v['variant'].split('-')
        d=out/'variants'/v['variant']
        for i,u in enumerate(v['units']):
            assert u['name']==names[i]
            gp=d/'graphs'/u['name']/'surfels.bin'
            rp=d/'units'/u['name']/'record.json'
            record=json.loads(rp.read_text());record.pop('seconds')
            logical=H(json.dumps(record,sort_keys=True,separators=(',',':')).encode())
            base=f'trace/unit-{i}/group-{gi}/branch-{bi}'
            gh=hist[base+'/graph/surfels.bin']['sha256'];rh=hist[base+'/record.json']['sha256']
            assert sha(gp)==gh==u['graph_sha256'] and logical==rh
            prev=next(x for x in old['results'] if x['variant']==v['variant'])['graphs'][i]
            assert prev['graph_sha256']==gh and prev['record_logical_sha256']==rh
            rows.append({'variant':v['variant'],'unit':u['name'],'n':u['n'],'k':u['k'],
                         'historic_graph_sha256':gh,'historic_logical_record_sha256':rh,
                         'exact_graph_and_record':True})
    assert len(rows)==12
    assert sentinel=={k:snapshot(v) for k,v in [('work',work),('stock-runs',runs),('stock-runtime',checkout/'runtime'),('archived-slabs',slabs)]}
    assert not (work/'papyrus_mask_L4.npz').exists()
    assert events.read_text().splitlines()==['library','outputs']*3
    proof={'scope':'Actual one previously frozen real PH125 local M7 panel through exact run.sh + unwrap.sh + patched native trace --sweep experimental fixture route. Native path lookup only stubbed; actual sidecar and exact early binary, no planner mask or stock run, no timings.',
           'fixed_source_receipt':fixed,'variant_comparisons':rows,'exact_graphs':12,'exact_logical_records':12,
           'sidecar_trace_invocations':2,'stock_synthetic_isolation_sentinels_unchanged':True,
           'stock_runtime_binary_sha256_unchanged':sha(checkout/'runtime/bin/unroll-trace'),
           'archived_local_slabs_unchanged':True,'planner_mask_absent_before_after':True,
           'normal_maskless_rejected_before_output':True,'wrong_fixture_hash_rejected_before_output':True,
           'path_resolver_stub_only_calls':['library','outputs']*3,'actual_manifest_sha256':sha(out/'PIPELINE_SWEEP_COMPLETE.json'),
           'actual_sidecar_complete_sha256':sha(out/'COMPLETE.json'),'actual_log_sha256':actual_log,
           'negative_log_sha256':{'normal_maskless':reject_normal,'wrong_fixture_hash':reject_receipt},
           'source_sha256':{k:sha(p) for k,p in [('exact_upstream_run_sh',checkout/'run.sh'),('exact_upstream_unwrap_sh',checkout/'unroll/unwrap.sh'),('patched_pipeline_sh',checkout/'unroll/pipeline.sh'),('actual_dispatch',checkout/'unroll/sweep_dispatch.py'),('actual_sidecar',checkout/'unroll/sweep_units.py'),('historical_ledger',b/'source/evidence/historical_fingerprints.json')]},
           'limitations':'Private archived fixture validation only. No official mask, production-scale unit, whole stock run, new timing experiment, external adoption, or data acquisition. Stock sentinels deliberately synthetic, not fabricated scientific stock results.'}
    put(root/'REAL_FIXTURE_ROUTE_RECEIPT.json',proof)
    print(json.dumps({k:proof[k] for k in ('scope','exact_graphs','exact_logical_records','sidecar_trace_invocations','stock_synthetic_isolation_sentinels_unchanged','planner_mask_absent_before_after','normal_maskless_rejected_before_output','wrong_fixture_hash_rejected_before_output')},indent=2))

if __name__=='__main__':main()
