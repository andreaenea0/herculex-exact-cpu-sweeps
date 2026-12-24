#!/usr/bin/env bash
set -euo pipefail
umask 077
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
sha256sum -c MANIFEST.sha256
test -n "$TRACE_INC" && test -d "$TRACE_INC"
test -n "$LAYOUT_INC" && test -d "$LAYOUT_INC"
test "$#" -eq 1
BIN="$(realpath -m -- "$1")"
case "$BIN" in "$ROOT"|"$ROOT/"*) echo "Build output must be outside the source-only package" >&2; exit 2;; esac
test ! -e "$BIN"
mkdir -m 700 "$BIN"
SRC="$ROOT/src"
export ROOT BIN
build_trace() {
    gcc -std=gnu11 -O3 -ffp-contract=off -Wno-unused-parameter -Wno-unused-function -I"$TRACE_INC" -I"$TRACE_INC/x86_64-linux-gnu" -I"$SRC/unroll" -I"$SRC/unroll/winding/threads_cuda" -fopenmp "$1" "$SRC/unroll/trace_tiles.c" "$SRC/unroll/winding/level_solver.c" "$SRC/unroll/winding/sheet_flattening.c" "$SRC/unroll/winding/scroll_axis.c" -l:libtiff.so.6 -l:libjson-c.so.5 -lm -lpthread -o "$2" -march=native
}
# Use the shipped exactly pinned source; patch proof is separate. No device macros or fast-math.
build_trace "$SRC/unroll/trace_batch_port.c" "$BIN/late"
build_trace "$SRC/unroll/early.c" "$BIN/early"
gcc -std=gnu11 -O3 -ffp-contract=off -fopenmp -I"$LAYOUT_INC" -I"$LAYOUT_INC/x86_64-linux-gnu" -I"$TRACE_INC" -I"$TRACE_INC/x86_64-linux-gnu" -I"$SRC/unroll/winding" "$SRC/unroll/layout.c" "$SRC/unroll/winding/scroll_axis.c" -l:libjson-c.so.5 -l:libtiff.so.6 -l:libpng16.so.16 -l:libjpeg.so.62 -l:libzip.so.5 -lcrypto -lzstd -lm -o "$BIN/layout"
cc -O2 "$ROOT/tools/runner.c" -o "$BIN/runner"
gcc -std=gnu11 -O3 -ffp-contract=off -Wno-unused-parameter -Wno-unused-function -I"$TRACE_INC" -I"$TRACE_INC/x86_64-linux-gnu" -I"$SRC/unroll" -I"$SRC/unroll/winding/threads_cuda" -fopenmp "$SRC/unroll/fast.c" "$SRC/unroll/winding/level_solver.c" "$SRC/unroll/winding/sheet_flattening.c" "$SRC/unroll/winding/scroll_axis.c" -l:libtiff.so.6 -l:libjson-c.so.5 -lm -lpthread -o "$BIN/stitch"
python -B - <<'PYBUILD'
import os,pathlib,json,hashlib,subprocess,platform
R=pathlib.Path(os.environ['ROOT']);B=pathlib.Path(os.environ['BIN'])
H=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
ref=json.loads((R/'fixture/fixture_reference.json').read_text())['binaries']
actual={k:{'file':k,'sha256':H(B/k),'historical_sha256':v['sha256'],'historical_hash_match':H(B/k)==v['sha256']} for k,v in ref.items()}
receipt={'schema':'review build manifest v1','source_manifest_SHA':H(R/'MANIFEST.sha256'),'build_script_SHA':H(R/'tools/build.sh'),'compiler':subprocess.check_output(['gcc','--version'],text=True).splitlines()[0],'platform':platform.platform(),'binary_files':actual,'all_historical_binary_SHA_equal':all(v['historical_hash_match'] for v in actual.values()),'scope':'new build actual hashes; not external adoption or historical parity unless checked'}
with (B/'BUILD_MANIFEST.json').open('x') as f:json.dump(receipt,f,indent=2,sort_keys=True)
print(json.dumps(receipt,indent=2))
PYBUILD
