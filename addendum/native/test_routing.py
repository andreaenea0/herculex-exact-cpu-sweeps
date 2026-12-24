"""Synthetic command-routing tests. Stub sidecar and stock command; no scientific trace or network."""
import argparse,hashlib,json,os,pathlib,subprocess
P=pathlib.Path

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def write(p,s,executable=False):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s)
    if executable:p.chmod(0o700)

def put(p,x):
    write(p,json.dumps(x)+'\n')

def snapshot(root):
    return {str(p.relative_to(root)):sha(p) for p in root.rglob('*') if p.is_file()}

SIDE=r'''import argparse,hashlib,json,os,pathlib
p=argparse.ArgumentParser()
for k in ('work','slabs','early','plan','new-out'):p.add_argument('--'+k,required=True,type=pathlib.Path)
for k in ('tile-z','tile-yx','timeout'):p.add_argument('--'+k,type=int,required=True)
p.add_argument('names',nargs='+')
a=p.parse_args()
with open(os.environ['TEST_EVENTS'],'a') as f:f.write(json.dumps({'route':'sweep','names':a.names,'work':str(a.work),'slabs':str(a.slabs),'early':str(a.early),'plan':str(a.plan),'out':str(a.new_out),'tiles':[a.tile_z,a.tile_yx],'timeout':a.timeout})+'\n')
a.new_out.mkdir()
if os.environ.get('STUB_SWEEP_FAULT')=='partial':raise SystemExit(4)
variants=[]
for gi,g in enumerate(json.loads(a.plan.read_text())):
 for bi,b in enumerate(g['branches']):
  variant=f'{gi:03d}-{bi:03d}';d=a.new_out/'variants'/variant;rows=[]
  for n in a.names:
   graph=d/'graphs'/n/'surfels.bin';graph.parent.mkdir(parents=True)
   graph.write_bytes(b'STUB, NOT A SCIENTIFIC GRAPH')
   record=d/'units'/n/'record.json';record.parent.mkdir(parents=True)
   record.write_text('{}')
   rows.append({'name':n,'graph_sha256':hashlib.sha256(graph.read_bytes()).hexdigest(),'record_sha256':hashlib.sha256(record.read_bytes()).hexdigest()})
  (d/'stitch_args.json').write_text('{}')
  variants.append({'variant':variant,'units':rows})
if os.environ.get('STUB_SWEEP_FAULT')=='bad-receipt':variants.pop()
(a.new_out/'COMPLETE.json').write_text(json.dumps({'selected':a.names,'variants':variants}))
if os.environ.get('STUB_SWEEP_FAULT')=='mask-change':(a.work/'papyrus_mask_L4.npz').write_bytes(b'STUB_CHANGED')
'''

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--upstream',required=True,type=P)
    ap.add_argument('--new-test',required=True,type=P)
    a=ap.parse_args();up=a.upstream.resolve(strict=True);base=a.new_test.resolve();base.mkdir()
    source=P(__file__).resolve().parent
    original_hash=sha(up/'pipeline.sh')
    assert original_hash=='3b4a1ec367ab888ac15ce3d62e1005a0dca87f49d1660db93b21806b56a0a7aa'
    library=base/'library';outputs=base/'outputs';work=library/'cache/unroll/S-T';runs=outputs/'runs/unroll/S-T';slabs=base/'slabs';early=base/'external-bin/early';plan=base/'sweep-plan.json'
    row=lambda name,z0,z1:dict(name=name,z0=z0,z1=z1,y0=0,y1=8,x0=0,x1=8)
    names=['unit_z00000_00008','unit_z00004_00012']
    put(work/'units_plan.json',[row(names[0],0,8),row(names[1],4,12)])
    put(work/'scan.json',{'scroll':'S','scan':'T','curl':1,'voxel_um':9.362,'m7_url':'fixture://not-fetched'})
    put(work/'axis.json',{'knots_z_x_y':[]})
    write(work/'papyrus_mask_L4.npz','STUB MASK')
    write(work/'units'/names[0]/'record.json','STOCK SIGNATURE SENTINEL')
    write(work/'graphs'/names[0]/'surfels.bin','STOCK GRAPH SENTINEL')
    write(runs/'pieces'/'sentinel','STOCK RUN SENTINEL')
    for n in names:write(slabs/(n+'.npy'),'STUB LOCAL SLAB, NO SCIENTIFIC INPUT')
    write(early,'#!/bin/sh\nexit 99\n',True)
    put(plan,[{'patch_r':4,'bridge':28,'skip_cost':.35,'branches':[{'min_votes':4},{'min_votes':6}]}])
    event=base/'events.jsonl';event.touch()
    env={**os.environ,'UNROLL_MODE':'m7','UNROLL_M7_SOURCE':'published','UNROLL_TRACE_IO':'file',
         'UNROLL_WORK':str(work),'UNROLL_RUNS':str(runs),'TEST_LIBRARY':str(library),'TEST_OUTPUTS':str(outputs),'TEST_EVENTS':str(event)}
    for k in ('UNROLL_ANCHOR','UNROLL_TRACE_ARGS','UNROLL_SET','STUB_SWEEP_FAULT'):env.pop(k,None)
    orig=base/'original';patched=base/'patched'
    for checkout in (orig,patched):
        (checkout/'unroll/winding').mkdir(parents=True)
        write(checkout/'run.sh','#!/bin/sh\nif [ "$1" = unroll ]; then exec unroll/unwrap.sh "$@"; fi\ncase "$2" in library) printf "%s\\n" "$TEST_LIBRARY";; outputs) printf "%s\\n" "$TEST_OUTPUTS";; *) exit 88;; esac\n',True)
        write(checkout/'unroll/unwrap.sh',(up/'unwrap.sh').read_text(),True)
        write(checkout/'unroll/build.sh','#!/bin/sh\nprintf \'{"route":"build"}\\n\' >> "$TEST_EVENTS"\n',True)
        write(checkout/'unroll/units.py','import json,os,sys\nwith open(os.environ["TEST_EVENTS"],"a") as f:f.write(json.dumps({"route":"stock","args":sys.argv[1:]})+"\\n")\n')
        write(checkout/'unroll/sweep_units.py',SIDE)
        write(checkout/'unroll/pipeline.sh',(up/'pipeline.sh').read_text(),True)
        if checkout==patched:
            with (source/'pipeline_trace_sweep.patch').open('rb') as f:
                subprocess.run(['patch','-p1','--batch','--forward'],cwd=checkout,stdin=f,check=True)
            write(checkout/'unroll/sweep_dispatch.py',(source/'sweep_dispatch.py').read_text())
    initial={k:snapshot(v) for k,v in [('work',work),('runs',runs),('slabs',slabs)]}
    checks=[]
    def invoke(checkout,args,label,expected=True,extra=None):
        event.write_text('')
        q=subprocess.run([str(checkout/'run.sh'),'unroll','S','T','trace',*map(str,args)],
                         cwd=checkout,env={**env,**(extra or {})},capture_output=True,text=True,timeout=10)
        ok=q.returncode==0
        assert ok==expected,(label,q.returncode,q.stderr,q.stdout)
        observed=[json.loads(line) for line in event.read_text().splitlines()]
        checks.append({'case':label,'expected_success':expected,'observed_success':ok,
                       'routes':[r['route'] for r in observed]})
        return observed
    for args,label in [([names[0]],'single-stock'),([], 'all-stock')]:
        x=invoke(orig,args,'original-'+label);y=invoke(patched,args,'patched-'+label)
        assert x==y and x[0]=={'route':'build'} and x[1]=={'route':'stock','args':args or names}
    def sweep(out,selected=names):
        return ['--sweep','--slabs',slabs,'--early',early,'--plan',plan,'--new-out',out,*selected]
    out=work.parent/(work.name+'-sweep-ok')
    o=invoke(patched,sweep(out)+['--tile-z','96','--tile-yx','128','--timeout','30'],'opt-in-success')
    assert len(o)==1 and o[0]['route']=='sweep' and o[0]['names']==names and o[0]['work']==str(work)
    assert o[0]['tiles']==[96,128] and o[0]['timeout']==30
    rec=json.loads((out/'PIPELINE_SWEEP_COMPLETE.json').read_text())
    assert rec['variant_directories']==['000-000','000-001'] and rec['selected']==names
    assert rec['sidecar_complete_sha256']==sha(out/'COMPLETE.json')
    for label,extra in [('wsm',{'UNROLL_MODE':'wsm'}),('ct',{'UNROLL_M7_SOURCE':'ct'}),('anchor',{'UNROLL_ANCHOR':'1'}),('trace-arg',{'UNROLL_TRACE_ARGS':'--bridge 20'}),('stream',{'UNROLL_TRACE_IO':'stream'})]:
        d=work.parent/(work.name+'-sweep-'+label)
        assert not invoke(patched,sweep(d),label,False,extra) and not d.exists()
    for label,bad,ns in [('existing',out,names),('inside-work',work/'bad',names),('stock-run',runs/'bad',names),('non-sibling',base/'bad',names),('duplicate',work.parent/(work.name+'-sweep-duplicate'),[names[0],names[0]]),('unknown',work.parent/(work.name+'-sweep-unknown'),['unknown']),('empty',work.parent/(work.name+'-sweep-empty'),[])]:
        assert not invoke(patched,sweep(bad,ns),label,False)
        if label!='existing':assert not bad.exists()
    override=work.parent/(work.name+'-sweep-override')
    assert not invoke(patched,sweep(override)+['--work',str(base)],'private-arg-override',False) and not override.exists()
    # Scan binding: use separate synthetic modified config then restore untouched sentinel bytes.
    cfg=work/'scan.json';saved=cfg.read_bytes();c=json.loads(saved);c['scan']='wrong';put(cfg,c)
    bad=work.parent/(work.name+'-sweep-wrongscan')
    assert not invoke(patched,sweep(bad),'wrong-scan',False) and not bad.exists();cfg.write_bytes(saved)
    # Large units are rejected before touching sidecar.
    pl=work/'units_plan.json';saved=pl.read_bytes();u=json.loads(saved);u[0]['y1']=4096;u[0]['x1']=4096;put(pl,u)
    bad=work.parent/(work.name+'-sweep-large')
    assert not invoke(patched,sweep(bad,[names[0]]),'over-cap',False) and not bad.exists();pl.write_bytes(saved)
    for fault in ('partial','bad-receipt','mask-change'):
        bad=work.parent/(work.name+'-sweep-'+fault)
        masked=work/'papyrus_mask_L4.npz';saved=masked.read_bytes()
        o=invoke(patched,sweep(bad),fault,False,{'STUB_SWEEP_FAULT':fault})
        assert len(o)==1 and o[0]['route']=='sweep' and not (bad/'PIPELINE_SWEEP_COMPLETE.json').exists()
        masked.write_bytes(saved)
    assert initial=={k:snapshot(v) for k,v in [('work',work),('runs',runs),('slabs',slabs)]}
    # Stock signature input files are not changed by the patch.
    upstream={n:sha(up/n) for n in ('plan.py','units.py','fetch.py','trace_stream.py','pipeline.sh','unwrap.sh')}
    assert sha(up/'pipeline.sh')==original_hash
    result={'scope':'synthetic CLI routing: stub stock build/trace and stub sidecar; no actual scientific trace, fetch, or performance claim',
            'default_routes_equal':True,'stock_input_files_unchanged':True,'checks':checks,'upstream_sha256':upstream,
            'patch_sha256':sha(source/'pipeline_trace_sweep.patch'),'dispatch_sha256':sha(source/'sweep_dispatch.py')}
    put(base/'ROUTING_TEST_RECEIPT.json',result)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
