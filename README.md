# Exact staged configurations for HerculeX (CPU M7)

Experimental, opt-in acceleration for **configuration sweeps**, not a new unwrapping or ink model. Based on [HerculeX](https://github.com/adambetka2/herculex) commit [`c1fe85f`](https://github.com/adambetka2/herculex/commit/c1fe85f73371fb6f9c4eab254bbe1e91dc6d7f5b). This is an independent reproducibility package, not an upstream-endorsed integration.

## What changes

The existing late-branch CPU prototype shares a trace among `min_votes` alternatives. The staged variant additionally shares the immutable native crest/direct-edge/adjacency prefix through `edge_index` across three different patch-radius, bridge and skip-cost settings. Each group proceeds separately through its winding and merge alternatives. Local CPU-only execution, one worker, serial copy-on-write branches, absent destination, immutable input surface, failure on any incomplete branch. Both arms use the same exact stitch and stock layout. The reference is our prior local late-batch composite, **not pristine upstream**. Single-config paths, WSM and CUDA are not benchmarked here. The standalone workflow is not a drop-in flag for upstream `units.py` or its cache.

## Measured result

Three frozen real public M7 panels from PHerc. 125 and 841, six configurations per panel, two overlapping native units per workflow, two paired repetitions (late→early, early→late). The six configurations are fixed; no score tuning or parameter promotion. Each experiment executes 12 complete workflows, 144 graphs, 72 stitch/layout outputs, 192 child jobs. The stopwatch includes native M7 decode, trace, stitch and layout; excludes postprocessing audit and archival. Linux CPU, AMD EPYC 9V74, GCC 14.2, single thread. All three are on the **same host**.

| Experiment | Late CPU (s) | Staged CPU (s) | CPU speedup | Wall (s), late → staged |
|---|---:|---:|---:|---:|
| Original | 66.193 | 33.813 | 1.958× | 61.457 → 31.627 |
| Isolated exact-binary replay | 64.779 | 36.014 | 1.799× | 61.360 → 34.130 |
| Fresh portable-source build and replay | 70.839 | 33.580 | 2.110× | 66.228 → 32.194 |

Every matched per-configuration logical output is identical, excluding only elapsed-time fields in `record.json` and container metadata in the ordered NPZ member comparison. See `evidence/actual_results.json` and `evidence/historical_fingerprints.json` (all relative paths and hashes, no raw data). The fresh portable-source build also reproduced the exact historical SHA-256 of all five executables. Thus the measured CPU reduction is about **44–53%** for these small fixed-six sweeps, not a single-configuration speedup. Runtime variation is visible; no extrapolation to full-scroll GPU/CPU production, improved sheet identity, accepted area, ink or community adoption. No independent operator or external host has reproduced this yet.

## Reproduction

1. Start from the extracted GitHub source archive in a clean directory, or from a clone use `git archive HEAD | tar -x -C /absolute/new/plain-package` (first create that empty destination). The fixture validator intentionally rejects `.git` metadata or any additional files in the package. Verify included text/source assets: `sha256sum -c MANIFEST.sha256`. The patches apply to the exact included sources (`early_branch.patch` against the prior composite, `stitch_exact.patch` against the pinned upstream stitch). Do not apply them directly to a different upstream trace. Use separate fresh build/run directories.
2. Install compatible **Linux CPU-only** GCC/OpenMP and distribution development libraries (libtiff, json-c, libpng, libjpeg, libzip, OpenSSL libcrypto, libzstd, libblosc; Python 3 and NumPy). The measured native environment was GCC Debian 14.2.0-19 on AMD EPYC 9V74. Use your own legitimate installed headers. Example:

   ```sh
   TRACE_INC=/usr/include LAYOUT_INC=/usr/include bash tools/build.sh /absolute/new/build-dir
   ```

   The script records actual `BUILD_MANIFEST.json` with the executable SHA-256; a different host/compiler may produce different hashes. No OpenMP device macros or fast-math. All five exact binary bytes were reproduced on the measured host from the standalone source layout.
3. Obtain your own authorized immutable M7 source chunks using the exact public source URLs, size and hashes in `fixture/fixture_reference.json`. Create a separate authorized assets root with a `source/` directory, and store each as `source/<sha>.blosc`. The `axis/` destination must not yet exist when running the axis derivation script. The reference data is intentionally **not included**. Obtain the exact historical center-line JSONs from the pinned public revision in `fixture/axis_source_references.json`, credited to Chase Hendrick / Scrolls Center Finder v1 and v2. Both exact historical files were verified available on 24 December 2026 at revision `99ea1e2bba1c3d53e36406e038a1378d9f19d1e3`. The dataset is listed CC BY-NC 4.0; the source-only code license is not a license to these data or derivative coordinates. Use only under applicable terms; the exact four output axis bytes are locally derived, not distributed here:

   ```sh
   python -B tools/derive_axes.py --raw-841 /authorized/raw841.json --raw-125 /authorized/raw125.json --new-axis-dir /authorized/assets/axis
   ```

   The script requires matching source bytes and derives both trace/layout forms deterministically; all four hashes must match. Missing or changed inputs stop, with no substitution, download, or imputation.
4. Prepare an absent run directory with exact assets and actual build manifest:

   ```sh
   python -B tools/prepare_fixture.py --package . --assets /authorized/assets --build /absolute/new/build-dir --new-run /absolute/new/run --mode new-rebuild
   ```

   Use `strict-historical-binaries` only if all five actual binary hashes match the frozen historical hashes. In the new run directory, run `OMP_NUM_THREADS=1 OMP_DYNAMIC=false OPENBLAS_NUM_THREADS=1 STITCH_GPU=0 STITCH_TIMES=1 python -B workflow.py`, then `python -B aggregate.py`. Keep all failures and no post-hoc changes. The workflow retains exact output payload archives and removes only verified redundant own intermediates. Existing resource guards: host memory >1.65M KiB, >200 MiB free before panel, >180 MiB before arm, >125 MiB before child, runtime >=1.25M KiB/85 MiB, sampled PSS <=235 MiB, child RSS <=250 MiB, timeout 120 s per child. Larger or different workloads are not validated.
5. From source package root, run `python -B tools/verify_outputs.py --package . --run /absolute/new/run`. It checks paired matched logical output equality and compares historical exact fingerprints separately. An external host mismatch is evidence to report, not a reason to silently replace frozen reference hashes. `tools/derive_reference.py` records the derivation of the public, data-free ledger from the immutable original proof receipts, which are not distributed. The ledger contains no private coordinates, raw data or payload bytes.

## Credits and licensing

HerculeX by Adam Betka, pinned upstream MIT notice in `LICENSE.upstream`; original modifications and standalone harness under MIT (`LICENSE`). M7/CT source reference: [Vesuvius Challenge](https://scrollprize.org/data_browser) and EduceLab. Axis data pointer and attribution: [SharpMeow/vesuvius-center-lines](https://huggingface.co/datasets/SharpMeow/vesuvius-center-lines), Chase Hendrick. No scan, mesh, axis coordinate file, model weights, ink interpretation, executable binary or private discovery data is distributed. Rights for independently acquired source data, derived coordinates and third-party system dependencies remain governed by their respective terms. No claim is made that data terms authorize prize use or public redistribution. The numerical benchmark demonstrates equivalent local outputs and lower CPU time only.
