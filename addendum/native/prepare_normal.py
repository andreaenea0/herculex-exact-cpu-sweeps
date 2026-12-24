"""Private full-mask local admission/prepare. NO native tracing, no network acquisition."""
import argparse,ctypes,ctypes.util,hashlib,importlib.util,json,math,os,pathlib,re,shutil,sys,xml.etree.ElementTree as ET
import numpy as np
P=pathlib.Path
H=lambda b:hashlib.sha256(b).hexdigest()
SCROLL='PHerc0125';SCAN='20250821151825'
L0=(20840,8387,8387);L4=(1303,525,525)
PREFIX='PHerc0125/volumes/20250821151825-9.362um-1.2m-113keV-masked.zarr/4/'
BASE='https://vesuvius-challenge-open-data.s3.us-east-1.amazonaws.com/'
CT4_SHA='04011de63806440610a80297577ce30fdef557480718f12c292fc3675f24c73f'
LIST_SHA='206f173ee697eb7b9253721e7e69db12b34bc5352b57cdbe9f36fcb4fed89749'
PLAN_SHA='0f8ad82addf94ea757c030af5aac35bb56f9501464919a3e52ed97c7612df7ef'
FETCH_SHA='0149eb3c3ade96ff4ed0cf2abd59f0a3ab865cb70da848c8d918d5d2c7f63247'
STOCK_TRACE_SHA='15a421e446f4474869f785e7af7b707a3476584c7f265abc20315c4a12a32df3'
EARLY_SHA='ecb39c78d962e764ccd48f83e98c5a7028f64aa4b92f20a7a321143d32e22881'
STOCK_STITCH_SHA='0d291d5d99d70a717573067a4558f747c63a622110fdf7f610716cc2c01d7a49'
UPSTREAM_TAR_SHA='9f6e411ca96924d5f28573c317438c5d0125c98543cd17b626681dfcc7708f30'

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text())
def put(p,x):
    with p.open('x') as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n')
def req(ok,msg):
    if not ok:raise ValueError(msg)
def verify(p,h):req(sha(p)==h,f'input hash mismatch: {p}')
def mem_avail():
    return int(next(l.split()[1] for l in P('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))*1024

def receipt_records(x):
    """Collect actual acquisition entries, not mere listing rows; root may provide nested receipt."""
    if isinstance(x,dict):
        if 'key' in x and 'sha256' in x:yield x
        for v in x.values():yield from receipt_records(v)
    elif isinstance(x,list):
        for v in x:yield from receipt_records(v)

def verify_full_source(meta,listing,receipt,chunks,reused_chunks,cache):
    verify(meta,CT4_SHA);verify(listing,LIST_SHA)
    m=read(meta)
    req((tuple(m['shape']),m['chunks'],m['dtype'],m['fill_value'],m['compressor'],m['order'],m['dimension_separator'])==(L4,[128]*3,'|u1',0,None,'C','/'),'wrong full L4 metadata')
    ns={'s':'http://s3.amazonaws.com/doc/2006-03-01/'}
    doc=ET.fromstring(listing.read_bytes())
    req(doc.findtext('s:IsTruncated',namespaces=ns)=='false','truncated listing')
    objects={}
    for entry in doc.findall('s:Contents',ns):
        k=entry.findtext('s:Key',namespaces=ns)
        req(k not in objects,'duplicate listing key')
        objects[k]={'size':int(entry.findtext('s:Size',namespaces=ns)),'etag':entry.findtext('s:ETag',namespaces=ns)}
    expected={PREFIX+f'{z}/{y}/{x}':(z,y,x) for z in range(math.ceil(L4[0]/128)) for y in range(math.ceil(L4[1]/128)) for x in range(math.ceil(L4[2]/128))}
    present=set(expected)&set(objects);absent=set(expected)-set(objects)
    req((len(expected),len(present),len(absent))==(275,98,177),'wrong complete roster')
    req(sum(objects[k]['size'] for k in present)==205520896,'unexpected present byte count')
    provenance=read(receipt)
    req(provenance['metadata_sha256']==sha(meta) and provenance['listing_sha256']==sha(listing),'acquisition metadata/listing mismatch')
    req(provenance['global_expected_chunks']==275 and provenance['present_chunks']==98 and set(provenance['absent_declared_fill_keys'])==absent,'acquisition roster or absent key mismatch')
    req(provenance['declared_fill_voxels']==165660719 and provenance['present_payload_bytes']==205520896,'acquisition quantity mismatch')
    records={}
    for r in receipt_records(provenance):
        k=r['key']
        if k not in present:continue
        # The acquisition receipt must explicitly bind retained actual bytes to listed/response ETag and successful GET.
        if r.get('http',r.get('status'))!=200:continue
        if r.get('listed_and_response_etag',r.get('etag'))!=objects[k]['etag']:continue
        if r.get('bytes')!=objects[k]['size'] or not re.fullmatch(r'[0-9a-f]{64}',r['sha256']):continue
        if k in records:req(records[k]['sha256']==r['sha256'],'contradictory duplicate acquisition record')
        records[k]=r
    req(set(records)==present,'receipt lacks actual verified HTTP200/ETag/SHA entry for one or more listed present keys')
    vol=np.load(cache,mmap_mode='r',allow_pickle=False)
    req(vol.dtype==np.uint8 and vol.shape==L4 and vol.flags.c_contiguous,'wrong cached full L4 shape/type')
    seen=set();retained=set();zero_fill=0
    for k,index in sorted(expected.items()):
        slices=tuple(slice(i*128,min((i+1)*128,n)) for i,n in zip(index,L4))
        lengths=tuple(s.stop-s.start for s in slices)
        a=vol[slices]
        if k in absent:
            req(not np.any(a),'listed absent fill region is not zero')
            zero_fill+=math.prod(lengths)
        else:
            name='chunk-'+k[len(PREFIX):].replace('/','-')+'.raw'
            p=chunks/name
            if not p.is_file():
                req(str(records[k].get('acquisition','')).startswith('retained partial acquisition'),'missing actual new present chunk')
                p=reused_chunks/name;retained.add(k)
            req(p.is_file(),'missing actual retained present chunk')
            raw=p.read_bytes()
            req(len(raw)==objects[k]['size']==128**3,'raw chunk length mismatch')
            req(hashlib.md5(raw).hexdigest()==objects[k]['etag'].strip('"'),'raw chunk ETag mismatch')
            req(H(raw)==records[k]['sha256'],'raw block SHA mismatch acquisition receipt')
            native=np.frombuffer(raw,np.uint8).reshape((128,128,128))[tuple(slice(0,n) for n in lengths)]
            req(np.array_equal(a,native),'full cache differs from retained verified source chunk')
            seen.add(k)
    req(seen==present and len(retained)==8 and zero_fill==165660719,'full cache coverage or retained-eight mismatch')
    return vol,{'source_url':BASE+PREFIX.rstrip('/'),'metadata_sha256':sha(meta),'listing_sha256':sha(listing),'acquisition_receipt_sha256':sha(receipt),
                'cache_npy_sha256':sha(cache),'official_present_keys_verified':len(seen),'official_absent_fill_keys_verified':len(absent),'retained_prior_present_keys_verified':len(retained),
                'absent_format_declared_fill_voxels':zero_fill,'present_payload_bytes':205520896,'shape_L4':list(L4),'shape_L0':list(L0)}

def verify_mask(vol,packed,raw,upstream):
    plan=upstream/'plan.py';fetch=upstream/'fetch.py';verify(plan,PLAN_SHA);verify(fetch,FETCH_SHA)
    req(mem_avail()>math.prod(L4)*8+1024**3,'insufficient memory for full stock planner recomputation')
    req(raw.stat().st_size==math.prod(L4),'wrong full raw mask byte size')
    spec=importlib.util.spec_from_file_location('pinned_upstream_plan_normal',plan)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    mask=module.ct_scroll_mask(vol,0.0)
    req(mask.dtype==np.bool_ and mask.shape==L4,'wrong derived mask')
    rawmap=np.memmap(raw,mode='r',dtype=np.uint8,shape=L4)
    req(np.array_equal(rawmap,mask),'raw mask not exact pinned full CT mask')
    with np.load(packed,allow_pickle=False) as m:
        req(set(m.files)=={'mask','shape'},'bad packed mask members')
        req(m['shape'].dtype.kind in ('i','u') and m['shape'].shape==(3,) and tuple(m['shape'])==L4,'bad packed mask shape')
        bits=m['mask'];req(bits.dtype==np.uint8 and np.array_equal(bits,np.packbits(mask,axis=-1)),'packed mask not exact incl padding')
    del rawmap
    proof={'mode':'ct','depth':0.0,'plan_sha256':PLAN_SHA,'fetch_sha256':FETCH_SHA,
           'full_mask_recomputed_exact':True,'raw_mask_sha256':sha(raw),'packed_mask_sha256':sha(packed),
           'mask_shape':list(L4),'mask_cells':int(mask.sum())}
    return mask,proof

def archived_units(b,arch,mask):
    frozen=read(b/'pristine_trace_125_z8736_w080/frozen.json');r=frozen['roster'][0]
    req(r['tag']=='125_z8736_w080' and len(r['source'])==1,'wrong archived panel')
    source=P(r['source'][0]['file']);data=source.read_bytes()
    req(H(data)==r['source'][0]['sha256'] and len(data)==r['source'][0]['bytes'],'archived M7 compressed source mismatch')
    lib=ctypes.CDLL(ctypes.util.find_library('blosc'));lib.blosc_decompress.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t];lib.blosc_decompress.restype=ctypes.c_int
    vol=np.empty((192,192,192),np.uint8)
    req(lib.blosc_decompress(data,vol.ctypes.data,vol.nbytes)==vol.nbytes,'M7 decode mismatch')
    req(np.all((vol==0)|(vol==255)),'unexpected M7 values')
    axis=P(r['axis']);verify(axis,r['axis_sha'])
    units=read(arch/'work/units_plan.json');selected=[u['name'] for u in units]
    req(len(units)==2 and len(set(selected))==2,'wrong local roster')
    slab_root=arch/'slabs';rows=[];masked=[]
    for i,((lo,hi),u) in enumerate(zip(r['windows'],units,strict=True)):
        name=u['name'];slab=slab_root/(name+'.npy');a=np.load(slab,mmap_mode='r',allow_pickle=False)
        o=r['native_origin_zyx'];bounds=tuple((u[k+'0'],u[k+'1']) for k in 'zyx')
        req(bounds==((o[0]+lo,o[0]+hi),(o[1],o[1]+192),(o[2],o[2]+192)),'local unit box not exact frozen')
        req(all(0<=a0<a1<=n for (a0,a1),n in zip(bounds,L0)),'unit outside full L0')
        req(a.dtype==np.uint8 and a.flags.c_contiguous and np.array_equal(a,vol[lo:hi]),'archived native slab mismatch')
        req(H(a.tobytes())==r['unit_receipts'][i]['source_native_sha256'],'native archived SHA mismatch')
        coords=[np.minimum(np.arange(x,y)//16,n-1) for (x,y),n in zip(bounds,L4)]
        out=np.empty_like(a)
        # Exact upstream fetch_box absolute global z indexing and np.where.
        for z,plane in enumerate(a):
            inside=mask[coords[0][z]][np.ix_(coords[1],coords[2])]
            out[z]=np.where(inside,plane,0)
        oracle=a*mask[np.ix_(*coords)]
        req(np.array_equal(oracle,out),'masked slab independent vectorized oracle mismatch')
        rows.append({'name':name,'unmasked_npy_sha256':sha(slab),'unmasked_native_sha256':H(a.tobytes()),
                     'masked_native_sha256':H(out.tobytes()),'nonzero_before':int(np.count_nonzero(a)),
                     'nonzero_after':int(np.count_nonzero(out)),'would_zero_nonzero':int(np.count_nonzero((a!=0)&(out==0)))})
        masked.append((name,out))
    return r,axis,units,rows,masked,source

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ('benchmark-root','archived-real','upstream','upstream-tgz','ct4-meta','ct4-listing','full-source-receipt',
              'ct4-raw-chunks','ct4-reused-chunks','ct4-cache','mask-npz','mask-u8','source-summary','mask-complete','stock-stitch','native-route-draft','new-workspace'):
        ap.add_argument('--'+k,type=P,required=True)
    a=ap.parse_args()
    # Entire verification before creating any prepared workspace or scientific output.
    source_dir=a.ct4_raw_chunks.resolve(strict=True);cache=a.ct4_cache.resolve(strict=True)
    packed=a.mask_npz.resolve(strict=True);raw=a.mask_u8.resolve(strict=True);upstream=a.upstream.resolve(strict=True)
    out=a.new_workspace.resolve();req(not os.path.lexists(out),'fresh workspace required')
    req(shutil.disk_usage(out.parent).free>1536*1024**2,'insufficient future workspace headroom')
    summary=a.source_summary.resolve(strict=True);complete=a.mask_complete.resolve(strict=True)
    sm=read(summary);mc=read(complete)
    req(sm['kind']=='official-existing' and sm['scroll']==SCROLL and sm['scan']==SCAN and sm['complete_L4'] is True and sm['mode']=='ct' and sm['depth']==0.0 and tuple(sm['L4_shape'])==L4 and tuple(sm['L0_shape'])==L0 and sm['source_L4_url']==BASE+PREFIX.rstrip('/'),'wrong full source summary')
    verify(cache,sm['cache_npy_sha256'])
    req(mc['source_receipt_sha256']==sha(summary) and mc['acquisition_sha256']==sha(a.full_source_receipt.resolve(strict=True)) and mc['source_cache_sha256']==sha(cache),'complete mask custody mismatch')
    req(mc['pinned_plan_sha256']==PLAN_SHA and mc['pinned_fetch_sha256']==FETCH_SHA and tuple(mc['mask_shape'])==L4,'wrong complete mask method')
    verify(raw,mc['mask_u8_sha256']);verify(packed,mc['mask_npz_sha256'])
    vol,sourceproof=verify_full_source(a.ct4_meta.resolve(strict=True),a.ct4_listing.resolve(strict=True),a.full_source_receipt.resolve(strict=True),source_dir,a.ct4_reused_chunks.resolve(strict=True),cache)
    mask,maskproof=verify_mask(vol,packed,raw,upstream);del vol
    req(maskproof['mask_cells']==mc['mask_true_cells'],'full mask cell count mismatch independent derivation')
    sourceproof.update(source_summary_sha256=sha(summary),mask_complete_sha256=sha(complete))
    b=a.benchmark_root.resolve(strict=True);arch=a.archived_real.resolve(strict=True)
    r,axis,units,rows,slabs,m7=archived_units(b,arch,mask);del mask
    verify(a.upstream_tgz.resolve(strict=True),UPSTREAM_TAR_SHA)
    stock=a.stock_stitch.resolve(strict=True);verify(stock,STOCK_STITCH_SHA)
    trace=b/'stock_trace';early=b/'build/early'
    verify(trace,STOCK_TRACE_SHA);verify(early,EARLY_SHA)
    plan=b/'source/fixture/early_plan.json';req(read(plan)==read(b/'pristine_trace_125_z8736_w080/frozen.json')['groups'],'wrong six-config plan')
    native=a.native_route_draft.resolve(strict=True)
    route_hashes={n:sha(native/n) for n in ('pipeline_trace_sweep.patch','sweep_dispatch.py','sweep_units.py')}
    req(route_hashes=={'pipeline_trace_sweep.patch':'6769fdf93960a3f594175fbbfe2099b72ee16a5a230974c12543aac7d9759b06','sweep_dispatch.py':'49da2c8588a706ae2f9294c2c7602858acc29611478dbfee578d149211e3398c','sweep_units.py':'19577bf2f632a463087cfbb96802fe5694931b33a0b458107dfc57c4002c7302'},'not verified hardened V3 normal route')
    out.mkdir(mode=0o700,exist_ok=False)
    work=out/'library/cache/unroll/PHerc0125-LOCAL-NORMAL-MASK';work.mkdir(parents=True)
    sd=out/'masked_slabs';sd.mkdir()
    cfg={'scroll':SCROLL,'scan':SCAN,'curl':1,'voxel_um':9.362,'m7_url':r['source'][0]['url'].rsplit('/',3)[0],
         'ct_url':BASE+PREFIX.rsplit('/',2)[0]+'/0','shape':','.join(map(str,L0)),
         'scope':'bounded experimental local units with genuine complete stock CT-derived mask; not native whole-scan roster'}
    put(work/'scan.json',cfg);put(work/'units_plan.json',units);shutil.copyfile(axis,work/'axis.json')
    shutil.copyfile(raw,work/'papyrus_mask_L4.u8');shutil.copyfile(packed,work/'papyrus_mask_L4.npz')
    verify(work/'papyrus_mask_L4.u8',maskproof['raw_mask_sha256']);verify(work/'papyrus_mask_L4.npz',maskproof['packed_mask_sha256'])
    for row,(name,arr) in zip(rows,slabs,strict=True):
        req(row['name']==name,'slab roster mismatch')
        p=sd/(name+'.npy');np.save(p,arr)
        row['masked_npy_sha256']=sha(p);req(H(np.load(p,mmap_mode='r',allow_pickle=False).tobytes())==row['masked_native_sha256'],'saved masked NPY mismatch')
    # Admission holds all private paths locally. Sanitized scientific result uses hashes and count only.
    inputs={str(p):sha(p) for p in (work/'scan.json',work/'units_plan.json',work/'axis.json',work/'papyrus_mask_L4.npz',work/'papyrus_mask_L4.u8',plan,trace,early,stock,cache,raw,packed,m7,a.full_source_receipt.resolve(strict=True),summary,complete,a.ct4_meta.resolve(strict=True),a.ct4_listing.resolve(strict=True),upstream/'plan.py',upstream/'fetch.py',upstream/'pipeline.sh',upstream/'unwrap.sh',a.upstream_tgz.resolve(strict=True),*(sd/(u['name']+'.npy') for u in units),*(arch/'slabs'/(u['name']+'.npy') for u in units))}
    put(out/'ADMISSION.json',{'scope':cfg['scope'],'admitted':True,'full_source':sourceproof,'full_mask':maskproof,'slabs':rows,
         'route_sha256':route_hashes,'input_sha256':inputs,'paths':{'work':str(work),'slabs':str(sd),'early':str(early),'trace':str(trace),'stitch':str(stock),'plan':str(plan),'native_route':str(native),'upstream':str(upstream),'upstream_tgz':str(a.upstream_tgz.resolve(strict=True))},
         'predeclared_flags':{'trace_min_nodes':200,'tile_z':128,'tile_yx':160,'stride':8,'draw_jobs':1,'stitch_min_nodes':400,'neighbours':4,'neighbours_trust':True,'scope':'no timing; all six configs; genuine full planner mask on both local slabs and stitch'},
         'limitations':'No official whole-scan units plan; bounded archived fixture boxes. No trace or stitch execution in admission.'})
    print('ADMISSION PASS: complete official full L4 cache and exact stock CT mask; independently exact masked local slabs; no trace executed.')

if __name__=='__main__':main()
