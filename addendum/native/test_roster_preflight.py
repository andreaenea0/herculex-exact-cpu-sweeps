"""Synthetic V3 path/roster ordering tests; no CT/M7, network, or scientific child."""
from pathlib import Path
import argparse, contextlib, hashlib, io, json, os, sys
from unittest.mock import patch
import sweep_dispatch as dispatch

H=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

def write(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(data)

def put(p,x):
    write(p,(json.dumps(x,sort_keys=True)+'\n').encode())

def fixture_case(root,case,mode):
    root.mkdir()
    work=root/'work';slabs=root/'slabs';runs=root/'stock-runs'
    early=root/'separate-bin/early';stock=root/'stock-bin/trace';sidecar=root/'sidecar.py'
    plan=root/'sweep-plan.json';fixture=root/'fixture.json';out=root/'work-sweep-test'
    names=['unitA','unitB']
    row=lambda name,z1=8,y1=8,x1=8:dict(name=name,z0=0,z1=z1,y0=0,y1=y1,x0=0,x1=x1)
    units=[row(n) for n in names]
    put(work/'scan.json',{'scroll':'S','scan':'T','curl':1,'voxel_um':9.362,'m7_url':'fixture://not-fetched'})
    put(work/'axis.json',{'synthetic':'no scientific axis'})
    if mode=='normal':
        write(work/'papyrus_mask_L4.npz',b'SYNTHETIC MASK ONLY')
    for n in names:
        write(slabs/(n+'.npy'),b'SYNTHETIC SLAB SENTINEL '+n.encode())
    write(early,b'#!/bin/sh\nexit 99\n');early.chmod(0o700)
    write(stock,b'SYNTHETIC STOCK BIN')
    write(sidecar,b'raise SystemExit(99)\n')
    put(plan,[{'branches':[{'min_votes':4}]}])
    outside=root/'outside-synthetic-sentinel.npy'
    write(outside,b'OUTSIDE SYNTHETIC SENTINEL; MUST NOT BE OPENED')
    if case=='malformed-second-separator':names[1]='nested/unitB'
    elif case=='malformed-second-parent':names[1]='../outside-synthetic-sentinel'
    elif case=='malformed-second-absolute':names[1]=str(root/'outside-synthetic-sentinel')
    elif case=='malformed-second-dot':names[1]='.unitB'
    elif case=='malformed-second-space':names[1]='unit B'
    elif case=='duplicate-selected':names[1]=names[0]
    elif case=='empty-selected':names=[]
    elif case=='second-symlink-outside':
        (slabs/'unitB.npy').unlink();(slabs/'unitB.npy').symlink_to(outside)
    elif case=='second-symlink-dangling':
        (slabs/'unitB.npy').unlink();(slabs/'unitB.npy').symlink_to(root/'nonexistent-synthetic-sentinel.npy')
    elif case=='second-missing':(slabs/'unitB.npy').unlink()
    elif case=='second-directory':
        (slabs/'unitB.npy').unlink();(slabs/'unitB.npy').mkdir()
    elif case=='second-unknown-but-contained':
        names[1]='unknown';write(slabs/'unknown.npy',b'UNKNOWN SYNTHETIC SLAB')
    elif case=='duplicate-plan':units[1]=units[0]
    elif case=='second-over-cap':units[1]=row('unitB',z1=4096,y1=4096,x1=8)
    elif case=='second-invalid-bounds':units[1]=row('unitB',z1=0)
    elif case=='outside-stock-metadata':
        (work/'axis.json').unlink();(work/'axis.json').symlink_to(outside)
    elif case!='valid':raise AssertionError(case)
    put(work/'units_plan.json',units)
    # This fixture is constructed outside the observed validation interval.
    # Fake native/source hashes deliberately represent only caller attestations.
    # Slab digests are computed for normal contained sentinel files; all malformed
    # paths have placeholders. The test never opens the outside sentinel via them.
    fs={
        'scope':'experimental_unmasked_frozen_local_fixture','min_nodes':48,'selected':names,
        'scan_sha256':H(work/'scan.json'),'units_plan_sha256':H(work/'units_plan.json'),
        'axis_sha256':H(work/'axis.json') if case!='outside-stock-metadata' else '0'*64,
        'sweep_plan_sha256':H(plan),'early_sha256':H(early),'source_block_sha256':'1'*64,
        'native_sha256':{n:'2'*64 for n in names},'slab_sha256':{}
    }
    for n in names:
        candidate=slabs/(n+'.npy')
        if n in ('unitA','unitB','unknown') and candidate.is_file() and not candidate.is_symlink():fs['slab_sha256'][n]=H(candidate)
        else:fs['slab_sha256'][n]='0'*64
    put(fixture,fs)
    args=['sweep_dispatch.py','--work',str(work),'--stock-runs',str(runs),'--stock-trace',str(stock),'--sidecar',str(sidecar),
          '--scroll','S','--scan','T','--','--slabs',str(slabs),'--early',str(early),'--plan',str(plan),'--new-out',str(out)]
    if mode=='fixture':args += ['--experimental-fixture-receipt',str(fixture)]
    args+=names
    return args,out,work,slabs,fixture,early,plan,outside

def one(root,case,mode):
    args,out,work,slabs,fixture,early,plan,outside=fixture_case(root,case,mode)
    opened=[];calls=[];original_open=Path.open
    def audited_open(self,*a,**kw):
        opened.append(self.resolve(strict=False))
        return original_open(self,*a,**kw)
    def forbid_child(*a,**kw):
        calls.append('child')
        raise AssertionError('no child may be invoked by these preflight-only tests')
    env={**os.environ,'UNROLL_MODE':'m7','UNROLL_M7_SOURCE':'published','UNROLL_TRACE_IO':'file','UNROLL_ANCHOR':'0'}
    env.pop('UNROLL_TRACE_ARGS',None)
    with patch.object(sys,'argv',args),patch.dict(os.environ,env,clear=True),patch.object(Path,'open',audited_open),patch.object(dispatch.subprocess,'run',forbid_child):
        if case=='valid':
            r,a=dispatch.split_args()
            result=dispatch.validate(r,a)
            assert result[5]==out and result[-1]==(fixture if mode=='fixture' else None)
            assert all(p in result[-2] for p in (slabs/'unitA.npy',slabs/'unitB.npy'))
            status=0
        else:
            try:
                with contextlib.redirect_stderr(io.StringIO()):
                    dispatch.main()
            except SystemExit as err:status=err.code
            else:raise AssertionError('invalid roster was accepted')
            assert status==2
    assert not calls and not out.exists()
    assert outside.resolve() not in opened
    metadata=[work/'scan.json',work/'units_plan.json']
    lexical_or_path={'malformed-second-separator','malformed-second-parent','malformed-second-absolute','malformed-second-dot','malformed-second-space',
                     'duplicate-selected','empty-selected','second-symlink-outside','second-symlink-dangling','second-missing','second-directory','outside-stock-metadata'}
    plan_errors={'second-unknown-but-contained','duplicate-plan','second-over-cap','second-invalid-bounds'}
    if case in lexical_or_path:
        assert opened==[],(case,mode,opened)
    elif case in plan_errors:
        assert opened==metadata,(case,mode,opened)
    elif mode=='fixture':
        assert opened==metadata+[fixture,work/'scan.json',work/'units_plan.json',work/'axis.json',plan,early,slabs/'unitA.npy',slabs/'unitB.npy'],opened
    else:
        assert opened==metadata,opened
    def role(p):
        if p==outside:return 'outside-sentinel'
        if p==fixture:return 'fixture'
        if p==early:return 'early'
        if p==plan:return 'sweep-plan'
        if work in p.parents:return 'stock-'+p.name
        if slabs in p.parents:return 'contained-slab'
        return 'unexpected'
    return {'mode':mode,'case':case,'observed_status':status,'content_open_roles':[role(p) for p in opened],
            'child_invocations':len(calls),'output_created':out.exists(),'outside_sentinel_opened':outside.resolve() in opened,'PASS':True}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--new-test',type=Path,required=True)
    root=parser.parse_args().new_test.resolve();root.mkdir(exist_ok=False)
    cases=['malformed-second-separator','malformed-second-parent','malformed-second-absolute','malformed-second-dot','malformed-second-space',
           'duplicate-selected','empty-selected','second-symlink-outside','second-symlink-dangling','second-missing','second-directory',
           'second-unknown-but-contained','duplicate-plan','second-over-cap','second-invalid-bounds','outside-stock-metadata','valid']
    rows=[one(root/(mode+'-'+case),case,mode) for mode in ('normal','fixture') for case in cases]
    receipt={'scope':'synthetic CLI main refusal and valid validate-only ordering controls; instrument Path.open for every content read; no real CT/M7, no child or network',
             'dispatcher_sha256':H(Path(dispatch.__file__)), 'cases':len(rows),
             'negative_cases':sum(r['observed_status']!=0 for r in rows),
             'valid_preflight_controls':sum(r['observed_status']==0 for r in rows),
             'no_outside_content_read':all(not r['outside_sentinel_opened'] for r in rows),
             'no_child_or_output':all(r['child_invocations']==0 and not r['output_created'] for r in rows),
             'all_pass':all(r['PASS'] for r in rows),'tests':rows}
    put(root/'ROSTER_PREFLIGHT_RECEIPT.json',receipt)
    print(json.dumps({k:v for k,v in receipt.items() if k!='tests'},indent=2))
if __name__=='__main__':main()
