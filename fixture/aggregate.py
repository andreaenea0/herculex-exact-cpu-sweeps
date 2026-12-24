"""Independent final workflow parity and physical resource receipt from lossless archives."""
import json,pathlib,zipfile,hashlib
D=pathlib.Path('.')
S=json.load(open('summary.json'))
H=lambda x:hashlib.sha256(x).hexdigest()
aggregate=[]
def logical(fp):
 return {k:v.get('canonical_without_seconds',v.get('ordered_members',v['raw_sha']))for k,v in fp.items()}
for p in S['panels']:
 assert p['complete']and len(p['runs'])==4
 tag=p['row']['tag'];q=D/tag;rs=p['runs'];r0=rs[0];ref=logical(r0['output_fingerprints'])
 assert H(pathlib.Path(p['row']['axis']).read_bytes())==p['row']['axis_sha'] and H(pathlib.Path(p['row']['layout_axis']).read_bytes())==p['row']['layout_axis_sha']
 for src in p['row']['source']:assert H(pathlib.Path(src['file']).read_bytes())==src['sha256']
 trace_graphs=[k for k in ref if k.startswith('trace/')and k.endswith('/graph/surfels.bin')]
 layouts=[k for k in ref if k.startswith('variants/')and k.endswith('/layout/scroll_layout.json')]
 maps=[k for k in ref if k.startswith('variants/')and k.endswith('/pieces/mappings.txt')]
 assert len(trace_graphs)==12 and len(layouts)==len(maps)==6
 zp=q/'private_lossless_payload.zip';assert H(zp.read_bytes())==p['private_lossless_payload_sha']
 with zipfile.ZipFile(zp)as z:
  verified=set()
  for r in rs:
   assert logical(r['output_fingerprints'])==ref
   for k,v in r['output_fingerprints'].items():
    if k.startswith('unit-') and k.endswith('.npy'):
     # Exact native/projected temporary source hash in source receipt.
     assert v['raw_sha'] in {a['npy_sha'] for a in r['source_receipts']}
     continue
    h=v['raw_sha']
    if h not in verified:
     with z.open(h)as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h
     verified.add(h)
    if 'canonical_without_seconds'in v:
     a=json.loads(z.read(h));a.pop('seconds')
     assert H(json.dumps(a,sort_keys=True,separators=(',',':')).encode())==v['canonical_without_seconds']
    if 'ordered_members'in v:
     import io
     with zipfile.ZipFile(io.BytesIO(z.read(h)))as zz:
      assert zz.namelist()==list(v['ordered_members']) and {n:H(zz.read(n)) for n in zz.namelist()}==v['ordered_members']
  bytes0=sum(z.getinfo(v['raw_sha']).file_size for k,v in r0['output_fingerprints'].items()if not(k.startswith('unit-')and k.endswith('.npy')))
 by={}
 for arm in ['late','early']:
  a=[r for r in rs if r['arm']==arm];assert len(a)==2
  jobs=[j for r in a for j in r['jobs']]
  by[arm]=dict(CPU=sum(r['CPU']for r in a),wall=sum(r['wall']for r in a),trace_invocations=sum(j['category']=='trace'for j in jobs),
    stitch_invocations=sum(j['category']=='stitch'for j in jobs),layout_invocations=sum(j['category']=='layout'for j in jobs),
    max_individual_RSS_KiB=max(j['ru_maxrss_KiB']for j in jobs),max_sampled_PSS_incl_Python_KiB=max(j['peak_tree_including_python_PSS_KiB']for j in jobs),
    max_sampled_RSS_incl_Python_KiB=max(j['peak_tree_including_python_RSS_KiB']for j in jobs),max_observed_tree_processes=max(j['peak_tree_processes']for j in jobs),
    min_available_memory_KiB=min(j['minimum_mem_available_KiB']for j in jobs),min_free_disk_bytes=min(j['minimum_free_disk_bytes']for j in jobs))
 result=dict(tag=tag,scope=p['row']['scope'],trace_graph_count_per_roster=len(trace_graphs),complete_layout_count_per_roster=len(layouts),
    complete_layout_runs=len(rs)*len(layouts),reference_artifact_file_occurrences=len(ref)-2,reference_artifact_bytes=bytes0,
    independently_verified_unique_archive_files=len(verified),arms=by,
    CPU_speedup=by['late']['CPU']/by['early']['CPU'],wall_speedup=by['late']['wall']/by['early']['wall'])
 aggregate.append(result)
 print(tag,'CPU',round(by['late']['CPU'],3),round(by['early']['CPU'],3),'speed',round(result['CPU_speedup'],3),'wall',round(by['late']['wall'],3),round(by['early']['wall'],3),'PSS',by['late']['max_sampled_PSS_incl_Python_KiB'],by['early']['max_sampled_PSS_incl_Python_KiB'],flush=True)
(D/'AGGREGATE.json').write_text(json.dumps(aggregate,indent=2))
