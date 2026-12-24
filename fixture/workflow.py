import json,pathlib,subprocess,hashlib,ctypes,ctypes.util,numpy as np,os,re,shutil,time,signal,zipfile,sys,resource
D=pathlib.Path('.').resolve();F=json.load(open('frozen.json'))
ENV={**os.environ,'OMP_NUM_THREADS':'1','OMP_DYNAMIC':'false','OPENBLAS_NUM_THREADS':'1','STITCH_GPU':'0','STITCH_TIMES':'1'}
H=lambda b:hashlib.sha256(b).hexdigest()
M=lambda: int(next(l.split()[1] for l in open('/proc/meminfo') if l.startswith('MemAvailable:')))
FREE=lambda:shutil.disk_usage(D).free
def file_h(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
for k,v in F['binaries'].items():assert file_h(v['path'])==v['sha256']
B={k:v['path']for k,v in F['binaries'].items()}
def cpu_total():
 u=resource.getrusage(resource.RUSAGE_SELF);c=resource.getrusage(resource.RUSAGE_CHILDREN)
 return u.ru_utime+u.ru_stime+c.ru_utime+c.ru_stime
def proc_tree(pid):
 children={}
 for pp in pathlib.Path('/proc').iterdir():
  if not pp.name.isdecimal():continue
  try:
   par=int(next(l.split()[1] for l in (pp/'status').read_text().splitlines() if l.startswith('PPid:')))
   children.setdefault(par,[]).append(int(pp.name))
  except(FileNotFoundError,ProcessLookupError,PermissionError,StopIteration,OSError):pass
 out=[]
 def add(p,depth):
  if depth>8 or p in out:return
  out.append(p)
  for c in children.get(p,[]):add(c,depth+1)
 add(pid,0);return out
def one_memory(p):
 try:
  q={}
  for l in pathlib.Path(f'/proc/{p}/smaps_rollup').read_text().splitlines():
   if l.startswith(('Rss:','Pss:')):q[l.split(':')[0]]=int(l.split()[1])
  return q['Rss'],q['Pss'],1
 except(FileNotFoundError,ProcessLookupError,PermissionError,KeyError,OSError):return 0,0,0
def metrics(pid):
 # Physical aggregate PSS incl orchestrator; also record sum RSS before/after sharing.
 rows=[one_memory(p) for p in proc_tree(pid)]+[one_memory(os.getpid())]
 return tuple(sum(r[i] for r in rows)for i in range(3))
def run(cmd,tag,logdir,extra=None):
 assert M()>1650000 and FREE()>125*1024**2,('resource guard before invocation',M(),FREE())
 rpath=logdir/(tag+'.time');lpath=logdir/(tag+'.log')
 peak=[0,0,0];minmem=M();mindisk=FREE();start=time.monotonic();samples=0
 with lpath.open('wb') as log:
  p=subprocess.Popen([B['runner'],str(rpath),*cmd],env={**ENV,**(extra or {})},stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
  try:
   while p.poll() is None:
    m=metrics(p.pid);peak=[max(x,y) for x,y in zip(peak,m)];samples+=1
    minmem=min(minmem,M());mindisk=min(mindisk,FREE())
    if minmem<1250000 or mindisk<85*1024**2 or peak[1]>235*1024 or time.monotonic()-start>120:
     raise RuntimeError(('runtime resource guard',minmem,mindisk,peak))
    time.sleep(.05)
   assert p.returncode==0,(cmd,p.returncode,lpath.read_text()[-1500:])
  finally:
   if p.poll() is None:
    os.killpg(p.pid,signal.SIGTERM)
    try:p.wait(timeout=3)
    except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
 wall,user,sys_s,ru_rss=map(float,rpath.read_text().split())
 assert ru_rss<=250*1024
 return dict(command=cmd,wall=wall,CPU=user+sys_s,ru_maxrss_KiB=int(ru_rss),
   peak_tree_including_python_RSS_KiB=peak[0],peak_tree_including_python_PSS_KiB=peak[1],peak_tree_processes=peak[2],
   samples=samples,minimum_mem_available_KiB=minmem,minimum_free_disk_bytes=mindisk,
   log_sha=file_h(lpath),timing_sha=file_h(rpath))
def native_prepare(row,out):
 L=ctypes.CDLL(ctypes.util.find_library('blosc'));L.blosc_decompress.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t];L.blosc_decompress.restype=ctypes.c_int
 A=np.empty((192*len(row['source']),192,192),np.uint8)
 for i,s in enumerate(row['source']):
  b=pathlib.Path(s['file']).read_bytes();assert H(b)==s['sha256']and len(b)==s['bytes']
  assert L.blosc_decompress(b,A[i*192:(i+1)*192].ctypes.data,192**3)==192**3
 assert np.all((A==0)|(A==255))
 inputs=[]
 for i,(lo,hi) in enumerate(row['windows']):
  a=A[lo:hi];sha=H(a.tobytes());f=out/f'unit-{i}.npy';np.save(f,a)
  u=row['unit_receipts'][i];assert sha==u['source_native_sha256']
  assert H(np.load(f,mmap_mode='r').tobytes())==sha
  inputs.append(dict(path=str(f),native_sha=sha,npy_sha=file_h(f),shape=list(a.shape),z_range=u['box_zyx'][0]))
 del A
 return inputs
def trace_args(row,inp):
 z0,z1=inp['z_range'];oy,ox=row['native_origin_zyx'][1:]
 return [*F['trace_options'],'--surface',inp['path'],'--axis',row['axis'],'--sample',row['sample'],'--scan',row['scan'],'--voxel',row['voxel'],
 '--box',f'{z0}:{z1},{oy}:{oy+192},{ox}:{ox+192}']
def rec_fprint(path):
 rec=json.load(open(path));sec=rec.pop('seconds')
 return H(json.dumps(rec,sort_keys=True,separators=(',',':')).encode()),sec,rec
def capture_tree(out):
 fp={}
 for p in sorted(out.rglob('*')):
  if not p.is_file():continue
  rel=str(p.relative_to(out))
  if p.name=='record.json':
   h,sec,r=rec_fprint(p);fp[rel]=dict(canonical_without_seconds=h,raw_sha=file_h(p),seconds=sec,record=r)
  elif p.name=='arc_table.npz':
   with zipfile.ZipFile(p)as z:
    names=z.namelist();assert names==['edges.npy','cum.npy','centers.npy','rate.npy']
    fp[rel]=dict(ordered_members={k:H(z.read(k))for k in names},raw_sha=file_h(p))
  elif p.name.startswith('unit-')and p.suffix=='.npy':
   fp[rel]=dict(raw_sha=file_h(p))
  else:fp[rel]=dict(raw_sha=file_h(p))
 return fp
def logical(fp):
 return {k:(v.get('canonical_without_seconds',v.get('ordered_members',v['raw_sha'])) if 'raw_sha'in v else v['canonical_without_seconds'])for k,v in fp.items()}
def preserve_and_remove(out,zp):
 # Retain exact content-addressed compressed archive of all unique generated outputs.
 # Input NPY duplicates reproducible from frozen compressed blocks are separately verified.
 pairs=[(p,file_h(p))for p in sorted(out.rglob('*'))if p.is_file()and not(p.name.startswith('unit-')and p.suffix=='.npy')]
 with zipfile.ZipFile(zp,'a',compression=zipfile.ZIP_DEFLATED,compresslevel=1)as z:
  for p,h in pairs:
   if h not in z.NameToInfo:z.write(p,h)
 with zipfile.ZipFile(zp)as z:
  verified=set()
  for p,h in pairs:
   if h not in verified:
    with z.open(h)as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h
    verified.add(h)
   assert file_h(p)==h;p.unlink()
 for p in sorted([a for a in out.rglob('*')if a.is_dir()],key=lambda p:-len(p.parts)):p.rmdir()
 out.rmdir()
def complete_arm(row,arm,rep,q):
 assert M()>1650000 and FREE()>180*1024**2
 tag=f'{rep}-{arm}';out=q/f'tmp-{tag}';out.mkdir(exist_ok=False);logs=q/'logs';logs.mkdir(exist_ok=True)
 jobs=[];wall0=time.monotonic();cpu0=cpu_total()
 inputs=native_prepare(row,out);trace_root=out/'trace';trace_root.mkdir()
 for ui,inp in enumerate(inputs):
  dest=trace_root/f'unit-{ui}';a=trace_args(row,inp)
  if arm=='late':
   dest.mkdir()
   for gi,g in enumerate(F['groups']):
    b=dest/f'group-{gi:03d}'
    cmd=[B['late'],*a,'--out',str(b),'--patch-r',str(g['patch_r']),'--bridge',str(g['bridge']),'--skip-cost',str(g['skip_cost']),'--cpu-branch-plan',str(D/'late_plan.json')]
    j=run(cmd,f'{tag}-trace-{ui}-{gi}',logs);j['category']='trace';jobs.append(j)
  else:
   cmd=[B['early'],*a,'--out',str(dest),'--cpu-early-branch-plan',str(D/'early_plan.json')]
   j=run(cmd,f'{tag}-trace-{ui}',logs);j['category']='trace';jobs.append(j)
 stages=out/'variants';stages.mkdir()
 for gi,g in enumerate(F['groups']):
  for bi,_ in enumerate(g['branches']):
   qv=stages/f'{gi:03d}-{bi:03d}';qv.mkdir();stitch=qv/'pieces';stitch.mkdir();layout=qv/'layout';layout.mkdir()
   args=[]
   for ui,inp in enumerate(inputs):
    gd=trace_root/f'unit-{ui}'/f'group-{gi:03d}'/f'branch-{bi:03d}'/'graph'
    assert (gd/'surfels.bin').is_file()
    z=inp['z_range'];args+=['--unit',f'{gd}:{z[0]}:{z[1]}']
   cmd=[B['stitch'],*args,'--axis',row['axis'],'--sample',row['sample'],'--scan',row['scan'],'--voxel',row['voxel'],'--stride','8','--min-nodes',str(row['minnodes']),'--bridge',str(F['stitch_bridge']),'--out',str(stitch)]
   j=run(cmd,f'{tag}-stitch-{gi}-{bi}',logs,{'STITCH_DUMP':str(stitch/'mappings.txt')});j['category']='stitch';jobs.append(j)
   cmd=[B['layout'],'--pieces',str(stitch),'--out',str(layout),'--axis',row['layout_axis'],*F['layout_options']]
   j=run(cmd,f'{tag}-layout-{gi}-{bi}',logs);j['category']='layout';jobs.append(j)
 # True whole workflow stopwatch/resource bracket, before any audit/compression.
 wall=time.monotonic()-wall0;cpu=cpu_total()-cpu0
 fp=capture_tree(out)
 # Independently verify temporary inputs before removing their redundant NPY copy.
 for i in inputs:
  f=pathlib.Path(i['path']);assert file_h(f)==i['npy_sha']and H(np.load(f,mmap_mode='r').tobytes())==i['native_sha']
 return out,dict(arm=arm,rep=rep,wall=wall,CPU=cpu,jobs=jobs,source_receipts=inputs,output_fingerprints=fp)
def main():
 S=dict(frozen=F,panels=[])
 if (D/'summary_partial.json').exists():
  S=json.load(open('summary_partial.json'));assert S['frozen']==F
 done={p['row']['tag']for p in S['panels']if p.get('complete')}
 for row in F['roster']:
  if row['tag']in done:continue
  assert FREE()>200*1024**2
  q=D/row['tag'];q.mkdir(exist_ok=False);zp=q/'private_lossless_payload.zip';runs=[];ref=None
  panel=dict(row=row,runs=runs);S['panels'].append(panel)
  for rep in range(F['repetitions']):
   for arm in (['late','early']if rep==0 else['early','late']):
    out,r=complete_arm(row,arm,rep,q)
    fp=logical(r['output_fingerprints'])
    if ref is None:ref=fp
    assert fp==ref,(row['tag'],arm,rep,[k for k in set(fp)|set(ref)if fp.get(k)!=ref.get(k)][:10])
    runs.append(r)
    (D/'summary_partial.json').write_text(json.dumps(S,indent=2))
    for i in r['source_receipts']:
     f=pathlib.Path(i['path']);assert file_h(f)==i['npy_sha'];f.unlink()
    preserve_and_remove(out,zp)
    print(row['tag'],rep,arm,round(r['CPU'],3),round(r['wall'],3),max(j['peak_tree_including_python_PSS_KiB']for j in r['jobs']),FREE()//1024**2,flush=True)
  panel['private_lossless_payload_sha']=file_h(zp);panel['private_lossless_payload_bytes']=zp.stat().st_size;panel['complete']=True
  (D/'summary_partial.json').write_text(json.dumps(S,indent=2))
 (D/'summary.json').write_text(json.dumps(S,indent=2))
if __name__=='__main__':main()
