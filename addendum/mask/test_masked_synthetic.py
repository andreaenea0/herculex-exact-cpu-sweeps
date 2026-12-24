#!/usr/bin/env python3
"""Synthetic nontrivial mask test; never a papyrus evidence claim."""
import pathlib, argparse,json,hashlib,subprocess,sys,os
import numpy as np
from scipy import ndimage as ndi

def j(p,x):p.write_text(json.dumps(x,indent=2)+"\n")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p):a=json.loads(p.read_text());a.pop('seconds',None);return a
def tree(p):return {str(f.relative_to(p)):(rec(f) if f.name=='record.json' else sha(f)) for f in p.rglob('*') if f.is_file()}
def main():
 a=argparse.ArgumentParser()
 for k in ('new-test','early','sidecar','stock-stitch','upstream-plan'):a.add_argument('--'+k,type=pathlib.Path,required=True)
 a=a.parse_args();base=a.new_test.resolve();base.mkdir()
 work,slabs,logs=base/'work',base/'slabs',base/'logs'
 for d in (work,slabs,logs):d.mkdir()
 # Independent implementation of the pinned default CT >=10% zero branch for generated complete data.
 yy,xx=np.indices((12,12));ctplane=((xx-5.5)**2+(yy-5.5)**2<=4.9**2).astype(np.uint8)*125
 vol=np.tile(ctplane,(7,1,1));assert (vol==0).mean()>=.1
 mask=np.empty_like(vol,bool)
 for z in range(len(vol)):
  f=ndi.binary_fill_holes(ndi.binary_closing(vol[z]>0,iterations=2))
  lab,n=ndi.label(f);assert n
  sizes=ndi.sum(f,lab,range(1,n+1));mask[z]=ndi.binary_dilation(lab==(1+int(np.argmax(sizes))),iterations=1)
 assert 0<mask.sum()<mask.size
 cache=work/'ct_L4.npy';np.save(cache,vol)
 np.savez_compressed(work/'papyrus_mask_L4.npz',mask=np.packbits(mask,axis=-1),shape=np.array(mask.shape))
 mask.astype(np.uint8).tofile(work/'papyrus_mask_L4.u8')
 yy,xx=np.indices((192,192));r=np.hypot(xx-95.5,yy-95.5)
 native=np.maximum.reduce([np.exp(-.5*((r-rad)/1.8)**2) for rad in (31,49,67,85)])
 full=np.tile(np.round(255*native).astype(np.uint8),(112,1,1))
 support=mask[np.arange(112)//16][:,np.arange(192)//16][:,:,np.arange(192)//16]
 before=int(np.count_nonzero(full));full*=support
 after=int(np.count_nonzero(full));assert 0<after<before
 units=[dict(name=f'unit_z{lo:05d}_{hi:05d}',z0=lo,z1=hi,y0=0,y1=192,x0=0,x1=192) for lo,hi in [(0,64),(48,112)]]
 for u in units:np.save(slabs/(u['name']+'.npy'),full[u['z0']:u['z1']])
 j(work/'units_plan.json',units)
 j(work/'scan.json',dict(scroll='synthetic',scan='mask_test',curl=1,voxel_um=9.362,ct_url='synthetic://local/ct/0',m7_url='synthetic://local/m7/0',shape='112,192,192'))
 j(work/'axis.json',dict(knots_z_x_y=[[0,95.5,95.5],[112,95.5,95.5]]))
 source=base/'source_receipt.json';j(source,dict(kind='synthetic',scroll='synthetic',scan='mask_test',complete_L4=True,L0_shape=[112,192,192],L4_shape=list(mask.shape),mode='ct',source_L4_url='synthetic://local/ct/4',cache_npy_sha256=sha(cache),depth=0.0,source_provenance='generated test only, not official data'))
 plan=[dict(patch_r=r,bridge=b,skip_cost=c,branches=[dict(min_votes=v) for v in (4,6)]) for r,b,c in [(4,28,.35),(3,20,.2),(5,36,.5)]]
 pf=base/'plan.json';j(pf,plan)
 env={**os.environ,'OMP_NUM_THREADS':'1','OMP_DYNAMIC':'false','OPENBLAS_NUM_THREADS':'1','STITCH_GPU':'0','UNROLL_MODE':'m7','UNROLL_M7_SOURCE':'published'}
 for k in ('UNROLL_ANCHOR','UNROLL_TRACE_ARGS'):env.pop(k,None)
 def call(cmd,label,ok=True):
  with (logs/(label+'.log')).open('wb') as f:
   proc=subprocess.run([str(x) for x in cmd],env=env,stdout=f,stderr=subprocess.STDOUT,timeout=120)
  assert (proc.returncode==0)==ok,(label,proc.returncode)
 sweep=base/'sweep';names=[u['name'] for u in units]
 call([sys.executable,a.sidecar.resolve(),'--work',work,'--slabs',slabs,'--early',a.early.resolve(),'--plan',pf,'--new-out',sweep,*names],'sweep')
 helper=pathlib.Path(__file__).with_name('masked_stitch.py').resolve()
 common=[sys.executable,helper,'--work',work,'--slabs',slabs,'--sweep',sweep,'--upstream-plan',a.upstream_plan.resolve(),'--source-receipt',source,'--stock-stitch',a.stock_stitch.resolve(),'--stock-stitch-sha256',sha(a.stock_stitch.resolve())]
 result=base/'result';call(common+['--synthetic','--new-out',result],'masked-helper')
 receipt=json.loads((result/'COMPLETE.json').read_text())
 rows=[]
 for row in receipt['rows']:
  vid=row['variant'];d=sweep/'variants'/vid;dest=base/('direct-'+vid);dest.mkdir()
  # Direct ordinary native stitch invocation with verified synthetic mask, no wrapper-derived option reuse.
  args=[]
  for u in units:args+=['--unit',f'{d/"graphs"/u["name"]}:{u["z0"]}:{u["z1"]}']
  call([a.stock_stitch.resolve(),*args,'--axis',work/'axis.json','--mask',work/'papyrus_mask_L4.u8','--mask-dims','7,12,12','--sample','synthetic','--scan','mask_test','--curl','1','--stride','8','--voxel','9.362','--min-nodes','400','--neighbours','4','--neighbours-trust','--out',dest],'direct-'+vid)
  lhs,rhs=tree(dest),tree(result/vid);assert lhs==rhs;rows.append((vid,len(lhs),sum(k.endswith('/x.tif') for k in lhs)))
 call(common+['--new-out',base/'bad-scope'],'scope-rejected',False)
 raw=work/'papyrus_mask_L4.u8';original=raw.read_bytes();bad=bytearray(original);bad[0]=1-bad[0];raw.write_bytes(bad)
 try:call(common+['--synthetic','--new-out',base/'bad-mask'],'mask-rejected',False)
 finally:raw.write_bytes(original)
 assert not (base/'bad-mask').exists() and not (base/'bad-scope').exists()
 j(base/'RECEIPT.json',dict(scope='generated non-trivial complete L4 CT mask only; no real papyrus data or adoption claim',
                          mask_cells=int(mask.sum()),mask_total=int(mask.size),native_nonzero_before=before,native_nonzero_after=after,
                          branch_file_counts=rows,negative_cases=['synthetic-as-real rejected','changed raw mask refused'],
                          stock_stitch_sha256=sha(a.stock_stitch.resolve()),source_receipt_sha256=sha(source),mask_sha256=sha(raw)))
 print('PASS',int(mask.sum()),mask.size,before,after,rows)
if __name__=='__main__':main()
