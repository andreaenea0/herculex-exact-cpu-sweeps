#!/usr/bin/env python3
"""Read-only integrity check for source-only consolidation and optional exact prerequisites."""
from pathlib import Path, PurePosixPath
import argparse,hashlib,json

ROOT=Path(__file__).resolve().parent.parent
BASE_MANIFEST='6c2b5b84f29204df24972a7cdb1620de071c7b942dca029a695ccaad84dd1d59'

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def verify(root,expected_manifest=None):
    if expected_manifest and sha(root/'MANIFEST.sha256')!=expected_manifest:
        raise ValueError('incorrect exact manifest')
    files={}
    for line in (root/'MANIFEST.sha256').read_text().splitlines():
        h,n=line.split('  ',1);q=PurePosixPath(n)
        if q.is_absolute() or '..' in q.parts or n in files:raise ValueError('invalid manifest path')
        f=root/n
        if not f.is_file() or f.is_symlink() or root not in f.resolve().parents or sha(f)!=h:raise ValueError('file/hash mismatch: '+n)
        files[n]=h
    paths=list(root.rglob('*'))
    if any(p.is_symlink() for p in paths):raise ValueError('unexpected symlink')
    actual={str(f.relative_to(root)) for f in paths if f.is_file()}
    if actual!=set(files)|{'MANIFEST.sha256'}:raise ValueError('manifest inventory mismatch: use clean extracted archive')
    return files

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--base',type=Path,help='clean exact exported base commit 36b66bd1, independently obtained')
    a.add_argument('--upstream',type=Path,help='unmodified upstream checkout c1fe85f, independently obtained')
    opt=a.parse_args()
    files=verify(ROOT)
    sm=json.loads((ROOT/'evidence/SOURCE_MAP.json').read_text())
    for name,row in sm['copied_files'].items():
        if files.get(name)!=row['sha256']:raise ValueError('source-map digest mismatch: '+name)
    result={'addendum_text_files_verified':len(files),'source_map_files_verified':len(sm['copied_files']),'scope':'source text integrity only; no model, source data or timing result'}
    if opt.base:
        result['exact_base_files_verified']=len(verify(opt.base.resolve(strict=True),BASE_MANIFEST))
    if opt.upstream:
        up=opt.upstream.resolve(strict=True)
        a=json.loads((ROOT/'evidence/native_v2_default_route_regression.json').read_text())['upstream_sha256']
        b=json.loads((ROOT/'evidence/native_v2_real_fixture_receipt.json').read_text())['source_sha256']
        expected={'unroll/'+name:h for name,h in a.items()}
        expected['run.sh']=b['exact_upstream_run_sh']
        for n,h in expected.items():
            f=up/n
            if not f.is_file() or f.is_symlink() or sha(f)!=h:raise ValueError('upstream source mismatch: '+n)
        result['exact_unmodified_upstream_files_verified']=len(expected)
        result['upstream_commit_note']='check checkout commit separately; selected byte hashes are not a full tree certification'
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
