#!/usr/bin/env python3
"""Fail-closed review helper for an existing standard whole L4 mask.
No remote access; separate synthetic scope; no stock cache writes.
"""
import argparse,hashlib,importlib.util,json,math,os,pathlib,shutil,struct,subprocess,sys
import numpy as np

PLAN_SHA="0f8ad82addf94ea757c030af5aac35bb56f9501464919a3e52ed97c7612df7ef"
FETCH_SHA="0149eb3c3ade96ff4ed0cf2abd59f0a3ab865cb70da848c8d918d5d2c7f63247"
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text())
def put(p,x):
    with p.open('x') as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n')
def req(ok,msg):
    if not ok:raise ValueError(msg)
def verify(p,h):
    req(sha(p)==h,f'input hash mismatch: {p}')
def shape3(x):
    req(isinstance(x,list) and len(x)==3 and all(type(i) is int and i>0 for i in x),'invalid shape')
    return tuple(x)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--work',type=pathlib.Path,required=True)
    p.add_argument('--slabs',type=pathlib.Path,required=True)
    p.add_argument('--sweep',type=pathlib.Path,required=True)
    p.add_argument('--upstream-plan',type=pathlib.Path,required=True)
    p.add_argument('--source-receipt',type=pathlib.Path,required=True)
    p.add_argument('--stock-stitch',type=pathlib.Path,required=True)
    p.add_argument('--stock-stitch-sha256',required=True)
    p.add_argument('--new-out',type=pathlib.Path,required=True)
    p.add_argument('--synthetic',action='store_true',help='allow explicitly synthetic test only')
    p.add_argument('--timeout',type=int,default=120)
    a=p.parse_args()
    work,slabs,sweep,plan,source_receipt,stitch=[f.resolve(strict=True) for f in (a.work,a.slabs,a.sweep,a.upstream_plan,a.source_receipt,a.stock_stitch)]
    out=a.new_out.resolve()
    req(not out.exists() and all(out!=d and d not in out.parents for d in (work,slabs,sweep)),'fresh output outside all input roots required')
    verify(plan,PLAN_SHA);verify(plan.with_name('fetch.py'),FETCH_SHA);verify(stitch,a.stock_stitch_sha256)
    cfg=read(work/'scan.json');units=read(work/'units_plan.json');receipt=read(source_receipt)
    req(receipt.get('kind')==('synthetic' if a.synthetic else 'official-existing'),'explicit source kind does not match mode')
    req(receipt.get('scroll')==cfg.get('scroll') and receipt.get('scan')==cfg.get('scan'),'wrong source scan')
    req(receipt.get('complete_L4') is True,'complete global L4 source required (partial rejected)')
    mode=receipt.get('mode');req(mode in ('ct','m7'),'invalid planner mode')
    l0=shape3(receipt.get('L0_shape'));shape=shape3(receipt.get('L4_shape'))
    req(l0==tuple(int(v) for v in cfg['shape'].split(',')),'L0 shape not bound to scan config')
    req(all(n//16<=m<=(n+15)//16 for n,m in zip(l0,shape)),'L4 geometry not matching L0')
    source_url=cfg['ct_url'] if mode=='ct' else cfg['m7_url']
    req(source_url and source_url.rsplit('/',1)[1]=='0' and receipt.get('source_L4_url')==source_url.rsplit('/',1)[0]+'/4','wrong L4 source URL')
    if not a.synthetic:
        req(mode==('ct' if cfg.get('ct_url') else 'm7'),'wrong normal upstream planner source preference')
        req(isinstance(receipt.get('source_provenance'),str) and receipt['source_provenance'].strip(),'missing source provenance')
    cache=work/('ct_L4.npy' if mode=='ct' else 'm7_L4.npy')
    verify(cache,receipt['cache_npy_sha256'])
    raw=work/'papyrus_mask_L4.u8';packed=work/'papyrus_mask_L4.npz';axis=work/'axis.json'
    req(raw.stat().st_size==math.prod(shape),'mask byte length mismatch')
    vol=np.load(cache,mmap_mode='r',allow_pickle=False)
    req(vol.dtype==np.uint8 and vol.shape==shape and vol.flags.c_contiguous,'wrong cached L4 dtype/shape/order')
    # Deliberately only whole-volume derivation. No partial mask substitution.
    req(math.prod(shape)<=400_000_000,'local verification bound exceeded')
    mem=int(next(l.split()[1] for l in pathlib.Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))
    req(mem*1024>math.prod(shape)*8+1024**3,'insufficient safe host memory for full derivation')
    spec=importlib.util.spec_from_file_location('pinned_upstream_plan',plan)
    module=importlib.util.module_from_spec(spec);req(spec.loader is not None,'unable to load verified plan');spec.loader.exec_module(module)
    depth=receipt.get('depth')
    req(type(depth) in (float,int) and math.isfinite(depth) and depth>=0,'invalid depth')
    expected=module.ct_scroll_mask(vol,depth) if mode=='ct' else module.papyrus_mask(vol>0,depth)
    with np.load(packed,allow_pickle=False) as m:
        req(set(m.files)=={'mask','shape'},'unexpected npz mask members')
        req(m['shape'].shape==(3,) and m['shape'].dtype.kind in ('i','u') and tuple(m['shape'])==shape,'npz shape mismatch')
        bits=m['mask'];req(bits.dtype==np.uint8 and bits.shape==(*shape[:2],(shape[2]+7)//8),'bad mask pack format')
        # Exact byte-level packed representation, including unused zero bits.
        req(np.array_equal(bits,np.packbits(expected,axis=-1)),'npz not exact recomputed mask')
    rawmap=np.memmap(raw,mode='r',dtype=np.uint8,shape=shape)
    req(np.array_equal(rawmap,expected),'raw .u8 not exact recomputed mask')
    del vol,rawmap
    # Bind sweep to the same frozen work + authorized masked source slab blobs.
    r=read(sweep/'COMPLETE.json');initial=r['source_sha256']
    for f in (work/'scan.json',work/'units_plan.json',axis):
        req(str(f) in initial,'sweep missing source binding');verify(f,initial[str(f)])
    by_name={u['name']:u for u in units};names=r['selected']
    req(len(set(names))==len(names) and all(n in by_name and pathlib.Path(n).name==n and n not in ('.','..') for n in names),'bad selected units')
    for n in names:
        u=by_name[n];slab=(slabs/(n+'.npy')).resolve(strict=True)
        req(slabs in slab.parents and str(slab) in initial,'missing/incompatible slab binding');verify(slab,initial[str(slab)])
        arr=np.load(slab,mmap_mode='r',allow_pickle=False)
        bounds=tuple((u[k+'0'],u[k+'1']) for k in 'zyx')
        req(arr.dtype==np.uint8 and arr.shape==tuple(hi-lo for lo,hi in bounds),'bad masked slab')
        req(all(0<=lo<hi<=n0 for (lo,hi),n0 in zip(bounds,l0)),'slab outside complete scan dimensions')
        y,x=[np.minimum(np.arange(lo,hi)//16,n0-1) for (lo,hi),n0 in zip(bounds[1:],shape[1:])]
        for z,plane in enumerate(arr):
            include=expected[min((bounds[0][0]+z)//16,shape[0]-1)][np.ix_(y,x)]
            req(not np.any(plane[~include]),'nonzero M7 values outside actual standard mask: rerun on stock-masked slabs')
        del arr
    del expected
    guard={str(f):sha(f) for f in (raw,packed,cache,axis,work/'scan.json',work/'units_plan.json',source_receipt,plan,plan.with_name('fetch.py'),stitch)}
    # Graph+record hash checks, derive stock stitch args instead of trusting arbitrary list.
    jobs=[];variants=r['variants'];seen=set()
    for v in variants:
        vid=v['variant']
        req(len(vid)==7 and vid[:3].isdigit() and vid[3]=='-' and vid[4:].isdigit() and vid not in seen,'bad variant ID')
        seen.add(vid)
        d=sweep/'variants'/vid;args=[]
        req([x['name'] for x in v['units']]==names,'sweep unit roster mismatch')
        for x in v['units']:
            n=x['name'];u=by_name[n];g=d/'graphs'/n/'surfels.bin';rec=d/'units'/n/'record.json'
            verify(g,x['graph_sha256']);verify(rec,x['record_sha256'])
            guard[str(g)]=x['graph_sha256'];guard[str(rec)]=x['record_sha256']
            with g.open('rb') as f:ng,kg=struct.unpack('=qq',f.read(16))
            req(0<=kg<=ng and g.stat().st_size==16+ng*64 and (ng,kg)==(x['n'],x['k']),'graph length/header mismatch')
            req('prediction_method' not in read(rec),'stock cache signature impersonation rejected')
            if ng:args+=['--unit',f'{g.parent}:{u["z0"]}:{u["z1"]}']
        req(len(args)>=4,'need two nonempty graphs like stock stitch')
        jobs.append((vid,args))
    req(jobs,'no variants')
    out.mkdir(mode=0o700);(out/'logs').mkdir();rows=[]
    env={**os.environ,'OMP_NUM_THREADS':'1','OMP_DYNAMIC':'false','OPENBLAS_NUM_THREADS':'1','STITCH_GPU':'0'}
    for vid,args in jobs:
        dest=out/vid;dest.mkdir()
        cmd=[str(stitch),*args,'--axis',str(axis),'--mask',str(raw),'--mask-dims',','.join(map(str,shape)),
             '--sample',cfg['scroll'],'--scan',cfg['scan'],'--curl',str(cfg['curl']),'--stride','8',
             '--voxel',str(cfg['voxel_um']),'--min-nodes','400','--neighbours','4','--neighbours-trust','--out',str(dest)]
        with (out/'logs'/(vid+'.log')).open('wb') as f:
            q=subprocess.run(cmd,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=a.timeout)
        req(q.returncode==0,f'stock stitch failed: {vid}')
        req((dest/'record.json').is_file(),f'missing output record: {vid}')
        rows.append(dict(variant=vid,command=cmd,files={str(f.relative_to(dest)):sha(f) for f in sorted(dest.rglob('*')) if f.is_file()}))
    for f,x in guard.items():verify(pathlib.Path(f),x)
    put(out/'COMPLETE.json',dict(scope='synthetic mask plumbing only' if a.synthetic else 'existing user-supplied complete L4 cache, derivation and mask plumbing verified; provenance declared by user, not independently fetched',
         mask_shape=list(shape),mask_u8_sha256=guard[str(raw)],mask_npz_sha256=guard[str(packed)],
         source_npy_sha256=guard[str(cache)],source_receipt_sha256=guard[str(source_receipt)],
         plan_sha256=PLAN_SHA,fetch_sha256=FETCH_SHA,source_provenance=receipt.get('source_provenance'),
         selected=names,rows=rows))
if __name__=='__main__':main()
