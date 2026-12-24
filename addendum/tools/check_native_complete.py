#!/usr/bin/env python3
"""Optional metadata-only gate before invoking the unchanged whole-mask helper on a native sweep."""
from pathlib import Path
import argparse,hashlib,json

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sweep',type=Path,required=True)
    p.add_argument('--work',type=Path,required=True)
    a=p.parse_args()
    sweep=a.sweep.resolve(strict=True);work=a.work.resolve(strict=True)
    c=sweep/'COMPLETE.json';n=sweep/'PIPELINE_SWEEP_COMPLETE.json'
    if any(not q.is_file() or q.is_symlink() for q in (c,n)):raise ValueError('both ordinary native completion markers required')
    receipt=json.loads(c.read_text());native=json.loads(n.read_text())
    if native.get('scope')!='native planned local M7 sidecar dispatch; not stock cache/resume':
        raise ValueError('only ordinary planned native sweep; unmasked fixture rejected')
    if native.get('sidecar_complete_sha256')!=sha(c) or native.get('selected')!=receipt.get('selected'):
        raise ValueError('completion receipt mismatch')
    if native.get('variant_directories')!=[v['variant'] for v in receipt.get('variants',[])]:
        raise ValueError('variant roster mismatch')
    rawmask=work/'papyrus_mask_L4.npz'
    if not rawmask.is_file() or rawmask.is_symlink() or native.get('initial_input_sha256',{}).get(str(rawmask.resolve()))!=sha(rawmask):
        raise ValueError('normal planner mask binding missing or changed')
    print('Native completion metadata and packed mask binding verified. Independent source provenance and mask derivation still required.')
if __name__=='__main__':main()
