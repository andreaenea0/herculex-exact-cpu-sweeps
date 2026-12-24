"""One real genuine-full-mask normal native local route vs pristine stock trace and stitch.
Explicit admission required. No runtime comparison. No network, publication or stock cache writes.
"""
import argparse,hashlib,json,math,os,pathlib,re,shutil,struct,subprocess,tarfile
import numpy as np
from prepare_normal import sha,read,put,req,verify,mem_avail,EARLY_SHA,STOCK_TRACE_SHA,STOCK_STITCH_SHA,L4,UPSTREAM_TAR_SHA
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()

def snapshot(root):
    return {str(p.relative_to(root)):sha(p) for p in root.rglob('*') if p.is_file()}
def tree(root):
    result={}
    for p in sorted(root.rglob('*')):
        if not p.is_file():continue
        rel=str(p.relative_to(root))
        if p.name=='record.json':
            record=read(p);record.pop('seconds',None)
            result[rel]=H(json.dumps(record,sort_keys=True,separators=(',',':')).encode())
        else:result[rel]=sha(p)
    return result
def logical_record(p):
    r=read(p);req('prediction_method' not in r,'stock-cache signature impersonation')
    r.pop('seconds',None)
    return H(json.dumps(r,sort_keys=True,separators=(',',':')).encode())
def graph(p):
    with p.open('rb') as f:n,k=struct.unpack('=qq',f.read(16))
    req(0<=k<=n and p.stat().st_size==16+n*64,'incomplete graph')
    return n,k

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--workspace',required=True,type=P)
    ap.add_argument('--execute-after-admission',action='store_true',required=True)
    a=ap.parse_args();root=a.workspace.resolve(strict=True)
    admission=root/'ADMISSION.json';A=read(admission)
    req(A.get('admitted') is True and A['full_mask'].get('full_mask_recomputed_exact') is True and A['full_source']['official_present_keys_verified']==98 and A['full_source']['official_absent_fill_keys_verified']==177,'full source/mask not admitted')
    req(A['full_source']['shape_L4']==list(L4) and A['full_mask']['mask_shape']==list(L4),'wrong full mask')
    req(A['predeclared_flags']['trace_min_nodes']==200 and A['predeclared_flags']['stitch_min_nodes']==400,'wrong fixed defaults')
    for f,h in A['input_sha256'].items():verify(P(f),h)
    p=A['paths'];work=P(p['work']);slabs=P(p['slabs']);early=P(p['early']);trace=P(p['trace']);stitch=P(p['stitch']);plan=P(p['plan']);native=P(p['native_route']);upstream=P(p['upstream'])
    req(work.is_dir() and slabs.is_dir() and (work/'papyrus_mask_L4.npz').is_file() and (work/'papyrus_mask_L4.u8').is_file(),'admitted full mask unavailable')
    for n,h in A['route_sha256'].items():verify(native/n,h)
    verify(early,EARLY_SHA);verify(trace,STOCK_TRACE_SHA);verify(stitch,STOCK_STITCH_SHA)
    req(mem_avail()>2*1024**3 and shutil.disk_usage(root).free>512*1024**2,'insufficient execution headroom')
    cfg=read(work/'scan.json');units=read(work/'units_plan.json');selected=[u['name'] for u in units];req(len(units)==2 and len(set(selected))==2,'wrong local roster')
    req(cfg['scope'].startswith('bounded experimental local units'),'local plan must be labelled, not a full native roster')
    groups=read(plan);req(len(groups)==3 and all(len(g['branches'])==2 for g in groups),'wrong six configs')
    maskraw=work/'papyrus_mask_L4.u8';maskzip=work/'papyrus_mask_L4.npz';axis=work/'axis.json'
    verify(maskraw,A['full_mask']['raw_mask_sha256']);verify(maskzip,A['full_mask']['packed_mask_sha256'])
    for row in A['slabs']:verify(slabs/(row['name']+'.npy'),row['masked_npy_sha256'])
    # Create separate stock path sentinels. They are explicitly not stock scientific outputs or fake cache records.
    run=root/'normal_comparison_execution';run.mkdir(mode=0o700,exist_ok=False)
    outputs=root/'outputs';stock_runs=outputs/'stock-runs-sentinel'
    (stock_runs/'pieces').mkdir(parents=True)
    (stock_runs/'pieces'/'SENTINEL.txt').write_text('Synthetic isolation sentinel; not stock scientific output.\n')
    for sub in ('units','graphs'):
        (work/sub/'SENTINEL').mkdir(parents=True)
        (work/sub/'SENTINEL'/'SENTINEL.txt').write_text('Synthetic path sentinel only; not stock cache.\n')
    checkout=run/'checkout';(checkout/'unroll/winding').mkdir(parents=True);(checkout/'runtime/bin').mkdir(parents=True)
    tarpath=P(p['upstream_tgz']);verify(tarpath,UPSTREAM_TAR_SHA)
    with tarfile.open(tarpath,'r:gz') as t:raw=t.extractfile('herculex-c1fe85f73371fb6f9c4eab254bbe1e91dc6d7f5b/run.sh').read()
    (checkout/'run.sh').write_bytes(raw);(checkout/'run.sh').chmod(0o700)
    for n in ('unwrap.sh','pipeline.sh'):
        shutil.copyfile(upstream/n,checkout/'unroll'/n);(checkout/'unroll'/n).chmod(0o700)
    with (native/'pipeline_trace_sweep.patch').open('rb') as f:subprocess.run(['patch','-p1','--batch','--forward'],cwd=checkout,stdin=f,check=True)
    for n in ('sweep_dispatch.py','sweep_units.py'):shutil.copyfile(native/n,checkout/'unroll'/n)
    shutil.copyfile(trace,checkout/'runtime/bin/unroll-trace');(checkout/'runtime/bin/unroll-trace').chmod(0o700)
    resolver=run/'path_resolver_stub'
    resolver.write_text('#!/bin/sh\n[ "$1" = paths ] || exit 97\nprintf "%s\\n" "$2" >> "$TEST_PATH_EVENTS"\ncase "$2" in library) printf "%s\\n" "$TEST_LIBRARY";; outputs) printf "%s\\n" "$TEST_OUTPUTS";; *) exit 98;; esac\n');resolver.chmod(0o700)
    events=run/'path_events.txt';events.touch()
    env={**os.environ,'HERCULEX_NATIVE_BIN':str(resolver),'TEST_PATH_EVENTS':str(events),'TEST_LIBRARY':str(root/'library'),'TEST_OUTPUTS':str(outputs),
         'UNROLL_WORK':str(work),'UNROLL_RUNS':str(stock_runs),'UNROLL_MODE':'m7','UNROLL_M7_SOURCE':'published','UNROLL_TRACE_IO':'file',
         'OMP_NUM_THREADS':'1','OMP_DYNAMIC':'false','OPENBLAS_NUM_THREADS':'1','STITCH_GPU':'0'}
    for k in ('UNROLL_SET','UNROLL_ANCHOR','UNROLL_TRACE_ARGS'):env.pop(k,None)
    sentinel={k:snapshot(v) for k,v in [('work',work),('stock-runs',stock_runs),('stock-runtime',checkout/'runtime'),('masked-slabs',slabs)]}
    logs=run/'logs';logs.mkdir()
    def call(cmd,label,expected=True):
        req(mem_avail()>1650000*1024 and shutil.disk_usage(root).free>125*1024**2,'resource guard before child')
        log=logs/(label+'.log')
        with log.open('xb') as f:
            q=subprocess.run([str(x) for x in cmd],cwd=checkout,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=240)
        req((q.returncode==0)==expected,f'{label} failed; preserve log and stop')
        return sha(log)
    out=work.parent/(work.name+'-sweep-normal-real')
    candidate_cmd=[checkout/'run.sh','unroll','--mode','m7',cfg['scroll'],cfg['scan'],'trace','--sweep','--slabs',slabs,'--early',early,'--plan',plan,'--new-out',out,*selected]
    # One normal route invocation, NO experimental fixture option and no min-nodes override.
    route_log=call(candidate_cmd,'actual-normal-native-route')
    marker=read(out/'PIPELINE_SWEEP_COMPLETE.json');side=read(out/'COMPLETE.json')
    req(marker['scope']=='native planned local M7 sidecar dispatch; not stock cache/resume' and 'experimental_fixture_sha256' not in marker,'wrong experimental route')
    req(marker['sidecar_complete_sha256']==sha(out/'COMPLETE.json') and side['selected']==selected and marker['selected']==selected,'incomplete route')
    req(len(side['jobs'])==2 and all(j[j.index('--min-nodes')+1]=='200' for j in side['jobs']),'normal sidecar did not use 200')
    req(all('--cpu-early-branch-plan' in j and '--no-device' in j and '--skip-emit' in j for j in side['jobs']),'wrong staged trace flags')
    req(events.read_text().splitlines()==['library','outputs'],'native path resolver invoked for anything else')
    refs=run/'pristine_stock_trace';refs.mkdir()
    expected=[(gi,bi,g,b) for gi,g in enumerate(groups) for bi,b in enumerate(g['branches'])]
    req([v['variant'] for v in side['variants']]==[f'{gi:03d}-{bi:03d}' for gi,bi,_,_ in expected],'wrong variant roster')
    compare=[];stitch_jobs=[]
    for (gi,bi,g,b),v in zip(expected,side['variants'],strict=True):
        vid=v['variant'];req([u['name'] for u in v['units']]==selected,'incomplete branch roster')
        ref=refs/vid;ref.mkdir();staged=out/'variants'/vid;stock_args=[];candidate_args=[]
        for i,u in enumerate(units):
            n=u['name'];c=v['units'][i];dest=ref/n;dest.mkdir()
            box=','.join(f"{u[k+'0']}:{u[k+'1']}" for k in 'zyx')
            cmd=[trace,'--surface',slabs/(n+'.npy'),'--axis',axis,'--box',box,'--curl',str(cfg['curl']),
                 '--stride','8','--voxel',str(cfg['voxel_um']),'--min-nodes','200','--sample',cfg['scroll'],'--scan',cfg['scan'],
                 '--tile-z','128','--tile-yx','160','--draw-jobs','1','--no-device','--skip-emit','--out',dest,'--save-graph',dest,
                 '--patch-r',str(g['patch_r']),'--bridge',str(g['bridge']),'--skip-cost',str(g['skip_cost']),'--min-votes',str(b['min_votes'])]
            logsha=call(cmd,f'stock-trace-{vid}-{n}')
            gp=staged/'graphs'/n/'surfels.bin';rp=staged/'units'/n/'record.json';sp=dest/'surfels.bin';sr=dest/'record.json'
            verify(gp,c['graph_sha256']);verify(rp,c['record_sha256'])
            ns,ks=graph(sp);nc,kc=graph(gp)
            row={'variant':vid,'unit':n,'stock_n':ns,'stock_k':ks,'staged_n':nc,'staged_k':kc,
                 'stock_graph_sha256':sha(sp),'staged_graph_sha256':sha(gp),'stock_logical_record_sha256':logical_record(sr),
                 'staged_logical_record_sha256':logical_record(rp),'stock_trace_log_sha256':logsha}
            row['exact']=row['stock_graph_sha256']==row['staged_graph_sha256'] and row['stock_logical_record_sha256']==row['staged_logical_record_sha256']
            compare.append(row)
            # Retain exact partial trace proof even if later variant fails.
            (run/'TRACE_PARTIAL.json').write_text(json.dumps(compare,indent=2))
            if ns>0 and ks>0 and nc>0 and kc>0:
                stock_args+=['--unit',f"{dest}:{u['z0']}:{u['z1']}"]
                candidate_args+=['--unit',f"{gp.parent}:{u['z0']}:{u['z1']}"]
        stitch_jobs.append((vid,stock_args,candidate_args))
    req(len(compare)==12 and all(x['exact'] for x in compare),'graph/record parity mismatch: no stock stitch or overall success')
    req(all(len(sa)==len(ca)==4 for _,sa,ca in stitch_jobs),'at least one variant lacks two nonempty active graphs: no stock stitch or overall success')
    result=[];pieces=run/'pristine_stock_stitch';pieces.mkdir()
    opts=['--axis',axis,'--mask',maskraw,'--mask-dims',','.join(map(str,L4)),
          '--sample',cfg['scroll'],'--scan',cfg['scan'],'--curl',str(cfg['curl']),'--stride','8',
          '--voxel',str(cfg['voxel_um']),'--min-nodes','400','--neighbours','4','--neighbours-trust']
    for vid,sa,ca in stitch_jobs:
        sd=pieces/(vid+'-stock');cd=pieces/(vid+'-staged');sd.mkdir();cd.mkdir()
        # Same pristine stock stitch binary and whole mask, identical flags; only graph paths/output differ.
        stock_log=call([stitch,*sa,*opts,'--out',sd],f'stock-stitch-{vid}-stock')
        staged_log=call([stitch,*ca,*opts,'--out',cd],f'stock-stitch-{vid}-staged')
        l,r=tree(sd),tree(cd)
        req('record.json' in l and 'record.json' in r,'stock stitch output incomplete')
        diff=[k for k in sorted(set(l)|set(r)) if l.get(k)!=r.get(k)]
        rec=read(sd/'record.json')
        result.append({'variant':vid,'stock_logical_files':len(l),'staged_logical_files':len(r),
                       'stock_emitted_piece_count':rec['piece_count'],'staged_emitted_piece_count':read(cd/'record.json')['piece_count'],
                       'stock_logical_tree_sha256':H(json.dumps(l,sort_keys=True,separators=(',',':')).encode()),
                       'staged_logical_tree_sha256':H(json.dumps(r,sort_keys=True,separators=(',',':')).encode()),
                       'mismatches':diff,'stock_log_sha256':stock_log,'staged_log_sha256':staged_log})
        (run/'STITCH_PARTIAL.json').write_text(json.dumps(result,indent=2))
    req(len(result)==6 and all(not x['mismatches'] for x in result),'emitted stock-stitch tree mismatches')
    for f,h in A['input_sha256'].items():verify(P(f),h)
    req(sentinel=={k:snapshot(v) for k,v in [('work',work),('stock-runs',stock_runs),('stock-runtime',checkout/'runtime'),('masked-slabs',slabs)]},'stock path sentinel / source mutation')
    receipt={'scope':'real bounded local PH125 normal native trace --sweep default200 with genuine complete official CT planner mask, simultaneous pristine stock trace and native stock stitch comparison; no timing',
             'admission_sha256':sha(admission),'full_source':A['full_source'],'full_mask':A['full_mask'],'masked_slabs':A['slabs'],
             'normal_native_route_log_sha256':route_log,'pipeline_sweep_complete_sha256':sha(out/'PIPELINE_SWEEP_COMPLETE.json'),
             'sidecar_complete_sha256':sha(out/'COMPLETE.json'),'route_source_sha256':A['route_sha256'],
             'trace_binary_sha256':{'staged':sha(early),'pristine':sha(trace)},'stock_stitch_binary_sha256':sha(stitch),
             'trace_exact_graphs_and_logical_records':compare,'stitch_exact_logical_trees':result,
             'stock_synthetic_isolation_sentinels_unchanged':True,'graph_record_comparisons':12,'stitch_tree_comparisons':6,
             'staged_trace_invocations':2,'stock_trace_invocations':12,'stock_stitch_invocations_each_arm':6,
             'limitations':'Full CT mask verified, but bounded archived local boxes are explicit local plan, not actual whole-scan stock planner roster. Native path lookup only stubbed to avoid new runner build. No stock cache simulation, timing, layout, area improvement, external use/adoption or full-scroll claim.'}
    put(run/'NORMAL_ROUTE_EXACT_RECEIPT.json',receipt)
    print('NORMAL ROUTE EXACT PASS: 12 graphs/records and 6 logical stock-stitch trees, no timing result.')

if __name__=='__main__':main()
