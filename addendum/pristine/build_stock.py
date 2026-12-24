"""Build only pristine upstream trace using the exact, already released source layout.
No downloads. The original source package is immutable.
"""
import argparse, hashlib, json, os, pathlib, platform, subprocess

H=lambda p: hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
BASE_MANIFEST='6c2b5b84f29204df24972a7cdb1620de071c7b942dca029a695ccaad84dd1d59'
STOCK_SHA='15a421e446f4474869f785e7af7b707a3476584c7f265abc20315c4a12a32df3'

def verify_base(p):
    m=p/'MANIFEST.sha256'
    assert H(m)==BASE_MANIFEST, 'Wrong base release'
    names=set()
    for line in m.read_text().splitlines():
        h,k=line.split('  ',1)
        q=pathlib.PurePosixPath(k)
        assert not q.is_absolute() and '..' not in q.parts and k not in names
        assert (p/k).is_file() and H(p/k)==h,k
        names.add(k)
    assert {str(x.relative_to(p)) for x in p.rglob('*') if x.is_file()}==names|{'MANIFEST.sha256'}

def command(p,inc,out):
    s=p/'src/unroll'
    return ['gcc','-std=gnu11','-O3','-ffp-contract=off','-Wno-unused-parameter',
            '-Wno-unused-function',f'-I{inc}',f'-I{inc}/x86_64-linux-gnu',
            f'-I{s}',f'-I{s}/winding/threads_cuda','-fopenmp',
            str(s/'trace.c'),str(s/'trace_tiles.c'),str(s/'winding/level_solver.c'),
            str(s/'winding/sheet_flattening.c'),str(s/'winding/scroll_axis.c'),
            '-l:libtiff.so.6','-l:libjson-c.so.5','-lm','-lpthread','-o',str(out),
            '-march=native']

def main():
    os.umask(0o077)
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--package', required=True)
    ap.add_argument('--trace-inc', required=True)
    ap.add_argument('--new-build', required=True)
    ap.add_argument('--dry-run', action='store_true')
    a=ap.parse_args()
    p=pathlib.Path(a.package).resolve(strict=True)
    inc=pathlib.Path(a.trace_inc).resolve(strict=True)
    out=pathlib.Path(a.new_build).resolve()
    assert inc.is_dir() and not out.exists() and out!=p and p not in out.parents
    verify_base(p)
    cmd=command(p,inc,out/'stock_trace')
    if a.dry_run:
        print('Verified exact base source; dry run, no compiler invocation.'); print(json.dumps(cmd)); return
    out.mkdir(mode=0o700,exist_ok=False)
    with (out/'build.log').open('xb') as log:
        subprocess.run(cmd,check=True,stdout=log,stderr=subprocess.STDOUT)
    b=out/'stock_trace'
    receipt={'schema':'pristine stock rebuild v1','base_manifest_sha256':BASE_MANIFEST,
             'upstream_commit':'c1fe85f73371fb6f9c4eab254bbe1e91dc6d7f5b',
             'command':cmd,'compiler':subprocess.check_output(['gcc','--version'],text=True).splitlines()[0],
             'platform':platform.platform(),'binary_sha256':H(b),'historical_binary_sha256':STOCK_SHA,
             'historical_binary_equal':H(b)==STOCK_SHA,'build_log_sha256':H(out/'build.log'),
             'source_sha256':{str(x.relative_to(p/'src')):H(x) for x in sorted((p/'src').rglob('*')) if x.is_file()}}
    with (out/'STOCK_BUILD_MANIFEST.json').open('x') as f:json.dump(receipt,f,indent=2)
    print(json.dumps(receipt,indent=2))

if __name__=='__main__':main()
