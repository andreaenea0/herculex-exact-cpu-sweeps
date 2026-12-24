#!/usr/bin/env python3
"""Opt-in adapter between the stock planned M7 workflow and the separate local sweep sidecar.

No stock build, fetch, signature, unit/cache or stitch write. Explicitly prepared local slabs only.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text())


def input_file(p):
    p = Path(p).resolve(strict=True)
    if not p.is_file():
        raise ValueError(f'not a file: {p}')
    return p


def under(p, root):
    return p == root or root in p.parents


def split_args():
    # Keep internal routing arguments separate from all user options.
    args = sys.argv[1:]
    if '--' not in args:
        raise ValueError('explicit separator required')
    idx = args.index('--')
    internal = argparse.ArgumentParser(add_help=False)
    for k in ('work', 'stock-runs', 'stock-trace', 'sidecar', 'scroll', 'scan'):
        internal.add_argument('--' + k, required=True)
    routed = internal.parse_args(args[:idx])
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for k in ('slabs', 'early', 'plan', 'new-out'):
        cli.add_argument('--' + k, required=True, type=Path)
    cli.add_argument('--experimental-fixture-receipt', type=Path,
                     help='Explicit unmasked frozen-local fixture only; exact receipt requires historical min-nodes=48. Not native planner mode.')
    cli.add_argument('--tile-z', type=int, default=128)
    cli.add_argument('--tile-yx', type=int, default=160)
    cli.add_argument('--timeout', type=int, default=120)
    cli.add_argument('names', nargs='+')
    return routed, cli.parse_args(args[idx+1:])


def validate(r, a):
    if (not sys.platform.startswith('linux') or
        os.getenv('UNROLL_MODE', 'm7') != 'm7' or
        os.getenv('UNROLL_M7_SOURCE', 'published') != 'published' or
        os.getenv('UNROLL_ANCHOR', '0') != '0' or
        os.getenv('UNROLL_TRACE_ARGS') or
        os.getenv('UNROLL_TRACE_IO', 'auto') not in ('auto', 'file')):
        raise ValueError('published M7 Linux local CPU sweep only; no anchor, stock trace args or stream')
    if not all(p.is_absolute() for p in (a.slabs,a.early,a.plan,a.new_out)):
        raise ValueError('explicit absolute local paths required')
    work=Path(r.work).resolve(strict=True)
    runs=Path(r.stock_runs).resolve()
    stock=Path(r.stock_trace).resolve()
    sidecar=input_file(r.sidecar)
    slabs=a.slabs.resolve(strict=True)
    early=input_file(a.early)
    plan=input_file(a.plan)
    if not work.is_dir() or not slabs.is_dir() or not os.access(early, os.X_OK):
        raise ValueError('existing work/slab dirs and an executable separate early binary required')
    if under(early, stock.parent) or (stock.is_file() and early.samefile(stock)):
        raise ValueError('early binary must be separate from stock runtime/bin')
    if os.path.lexists(a.new_out):
        raise ValueError('output already exists, including symlinks')
    out=a.new_out.resolve()
    prefix=work.name+'-sweep-'
    suffix=out.name[len(prefix):]
    if (out.parent != work.parent or not out.name.startswith(prefix) or
        not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', suffix) or
        under(out,runs) or under(runs,out) or under(out,slabs) or under(slabs,out)):
        raise ValueError('new-out must be a fresh WORK-sweep-TAG sibling, separate from stock runs and slabs')
    # Validate the ENTIRE supplied roster and resolve contained ordinary slab files
    # before reading JSON or hashing anything. Never hash a raw caller-derived path,
    # even temporarily in the experimental fixture branch.
    if not a.names or any(not isinstance(n,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*',n) for n in a.names):
        raise ValueError('invalid unit name')
    if len(a.names)!=len(set(a.names)):
        raise ValueError('duplicate unit')
    slab_paths={}
    for name in a.names:
        slab=(slabs/(name+'.npy')).resolve(strict=True)
        if not under(slab,slabs) or not slab.is_file():
            raise ValueError('slab must be a regular file within the authorized slabs directory')
        slab_paths[name]=slab
    if not (8<=a.tile_z<=512 and 8<=a.tile_yx<=1024 and a.timeout>0):
        raise ValueError('bad tile or timeout')
    protected=[input_file(work/n) for n in ('scan.json','units_plan.json','axis.json')]
    fixture=None
    if a.experimental_fixture_receipt is None:
        protected.append(input_file(work/'papyrus_mask_L4.npz'))
    else:
        if not a.experimental_fixture_receipt.is_absolute() or os.path.lexists(work/'papyrus_mask_L4.npz'):
            raise ValueError('explicit mask-free fixture requires an absolute receipt and no planner mask')
        fixture=input_file(a.experimental_fixture_receipt)
    if any(not under(p,work) for p in protected):
        raise ValueError('stock planning inputs must be local within work')
    # Only stock planning metadata must be read here to establish membership and
    # size for every supplied unit. No fixture receipt or file hash is read until
    # the complete roster has passed these checks.
    cfg=read(protected[0])
    if cfg.get('scroll')!=r.scroll or cfg.get('scan')!=r.scan:
        raise ValueError('existing work scan.json does not match pipeline SCROLL SCAN')
    if not isinstance(cfg.get('m7_url'),str) or not cfg['m7_url']:
        raise ValueError('existing work has no published M7 source')
    units=read(protected[1])
    by={u['name']:u for u in units}
    if len(by)!=len(units):
        raise ValueError('duplicate unit')
    for name in a.names:
        if name not in by:
            raise ValueError('unknown planned unit: '+name)
        u=by[name]
        dims=[(u[k+'0'],u[k+'1']) for k in 'zyx']
        if any(type(lo) is not int or type(hi) is not int or lo<0 or lo>=hi for lo,hi in dims):
            raise ValueError('invalid planned native box')
        size=1
        for lo,hi in dims:
            size*=hi-lo
        if size>32*1024**2:
            raise ValueError('local sidecar cap: planned uint8 unit exceeds 32 MiB; no automatic split or fetch')
    if fixture is not None:
        f=read(fixture)
        if (f.get('scope')!='experimental_unmasked_frozen_local_fixture' or f.get('min_nodes')!=48 or
            f.get('selected')!=a.names or f.get('scan_sha256')!=sha(protected[0]) or
            f.get('units_plan_sha256')!=sha(protected[1]) or f.get('axis_sha256')!=sha(protected[2]) or
            f.get('sweep_plan_sha256')!=sha(plan) or f.get('early_sha256')!=sha(early) or
            not re.fullmatch(r'[0-9a-f]{64}',f.get('source_block_sha256','')) or
            set(f.get('slab_sha256',{}))!=set(a.names) or
            set(f.get('native_sha256',{}))!=set(a.names) or
            any(not re.fullmatch(r'[0-9a-f]{64}',v) for v in f['native_sha256'].values())):
            raise ValueError('experimental fixture receipt does not match local plan/binary/roster')
        # The source/native SHA relationship is supplied by the caller; this
        # dispatcher checks their format, not a CT/M7 decode. Only the contained
        # local NPY file digest is authenticated here.
        if any(f['slab_sha256'][name]!=sha(slab_paths[name]) for name in a.names):
            raise ValueError('experimental fixture receipt does not match local slabs')
    protected += list(slab_paths.values())
    protected += [early,plan,sidecar]
    if fixture is not None:protected.append(fixture)
    return work,runs,slabs,early,plan,out,sidecar,protected,fixture


def main():
    try:
        r,a=split_args()
        work,runs,slabs,early,plan,out,sidecar,protected,fixture=validate(r,a)
        initial={str(p):sha(p) for p in protected}
        cmd=[sys.executable,'-I',str(sidecar),'--work',str(work),'--slabs',str(slabs),
             '--early',str(early),'--plan',str(plan),'--new-out',str(out),
             '--tile-z',str(a.tile_z),'--tile-yx',str(a.tile_yx),'--timeout',str(a.timeout)]
        if fixture is not None:cmd += ['--min-nodes','48']
        cmd += a.names
        subprocess.run(cmd,check=True)
        if fixture is not None and os.path.lexists(work/'papyrus_mask_L4.npz'):
            raise ValueError('unexpected planner mask appeared during mask-free fixture')
        if any(sha(Path(p))!=h for p,h in initial.items()):
            raise ValueError('planning/slab/binary inputs changed during sweep')
        receipt=out/'COMPLETE.json'
        complete=read(receipt)
        wanted=[f'{gi:03d}-{bi:03d}' for gi,g in enumerate(read(plan)) for bi,_ in enumerate(g['branches'])]
        variants=complete.get('variants',[])
        if complete.get('selected')!=a.names or not wanted or [v.get('variant') for v in variants]!=wanted:
            raise ValueError('incomplete or inconsistent sidecar receipt')
        for v in variants:
            branch=out/'variants'/v['variant']
            if [u.get('name') for u in v.get('units',[])]!=a.names:
                raise ValueError('incomplete branch roster')
            if not (branch/'stitch_args.json').is_file():
                raise ValueError('missing branch stitch arguments')
            for u in v['units']:
                for key,path in [('graph_sha256',branch/'graphs'/u['name']/'surfels.bin'),
                                 ('record_sha256',branch/'units'/u['name']/'record.json')]:
                    if not under(path.resolve(strict=True),out) or sha(path)!=u[key]:
                        raise ValueError('sidecar branch artifact missing or changed')
        # A caller must require BOTH completion markers, never a partial branch or stock cache.
        proof={'scope':'native planned local M7 sidecar dispatch; not stock cache/resume',
               'scan':r.scan,'scroll':r.scroll,'selected':a.names,
               'sidecar_complete_sha256':sha(receipt),'initial_input_sha256':initial,
               'variant_directories':[v['variant'] for v in complete['variants']],
               'limitations':'prepared local slabs only; mask and source bytes hash checked; no proof of independent slab provenance; no automated stitch/layout'}
        if fixture is not None:
            proof.update(scope='experimental unmasked frozen fixture dispatch; not stock planner, cache, or full scroll',
                         experimental_fixture_sha256=sha(fixture),trace_min_nodes=48,planner_mask_present=False,
                         limitations='unmasked archived local fixture; exact local slab file SHA checked, caller-supplied source/native digest relationship not independently authenticated here; no planner mask created, no automatic stitch/layout')
        with (out/'PIPELINE_SWEEP_COMPLETE.json').open('x') as f:
            json.dump(proof,f,indent=2);f.write('\n')
        print('Local sweep complete; no stock unit/cache writes. Both completion markers required.')
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as e:
        print('trace --sweep: '+str(e),file=sys.stderr)
        raise SystemExit(2)


if __name__=='__main__':
    main()
