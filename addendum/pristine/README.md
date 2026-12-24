# Draft: exact pristine trace comparator (source-only addendum)

**Review draft, not published.** This addendum is separate from the released source archive at [commit 36b66bd1](https://github.com/andreaenea0/herculex-exact-cpu-sweeps/tree/36b66bd1ab6ca5f67362d2c3947f849cc694de15). Keep that archive and its manifest unchanged. It retains the stronger primary comparison against the prior exact late-batched composite (1.80–2.11× CPU). The addendum uses the same fixed source panel roster but provides a distinct, less optimized comparator: one pristine upstream trace.c execution for each of six configurations per native unit, versus a single staged execution per unit. Both arms use identical accelerated stitch and stock layout. No unchanged full upstream pipeline, single-configuration, GPU, full-scroll, increased area, anatomy, or ink claim.

## Actual completed separate experiment

Two counterbalanced pairs on each of three real fixed M7 panels, one held first, two already specified dev panels next. Each panel/run performs six configurations over two overlapping native source units, yielding 12 trace graphs and 6 stitch/layout outputs; stock makes 12 trace invocations and staged makes 2. Totals: 12 workflows, 144 graphs, 72 layout outputs, 228 child jobs. All 11,232 logical file checks across the runs match the old public historical ledger, including raw SHA and canonical record contents except the seconds field; NPZ container metadata excluded but ordered member bytes included. The raw payloads are privately retained and were independently checked; none is distributed. All 228 child log and timing receipts were independently verified. Whole-workflow timings include native load/decode, trace, stitch, layout, and local orchestration, but exclude output audit and private archival. Observed AMD EPYC 9V74, GCC 14.2, CPU only, one worker; both arms on same observed host. Exact elapsed time does not imply deterministic performance across hosts.

| Panel | Stock CPU (s) | Staged CPU (s) | CPU factor |
|---|---:|---:|---:|
| PHerc. 841 held | 112.772 | 17.410 | 6.478× |
| PHerc. 125 dev A | 47.557 | 8.890 | 5.349× |
| PHerc. 125 dev B | 49.731 | 12.676 | 3.923× |
| Pooled (not average factor) | 210.060 | 38.976 | 5.390× |

Pooled wall 190.341 → 36.555 s (5.207×). Individual and all-run receipts are summarized without private paths or raw assets in pristine_actual_results.json. An earlier copy of the experiment's frozen config erroneously retained the late-batch baseline string from the earlier fixture; the actual pristine commands and completion scope are authoritative. The new prepared config corrects that label; no historical receipt is modified. The post-experiment fresh rebuild reproduced the exact stock binary SHA-256, with no new timing; see pristine_stock_build_evidence.json. The addendum harness below adapts the observed workflow. Its V2 stock→early smoke mode was actually executed using all six exact binaries on PHerc. 125 dev A only: 873 historical logical files in each of two workflows, no historical/paired mismatch, 24 stock and 14 staged child log/time receipts verified, 648 unique raw payload members checked. The two other panels and reverse pairing were not rerun with the V2 wrapper. This was a usability test, not a second speed experiment. See WRAPPER_SMOKE_RECEIPT.json.

## Reproduce locally, using only independently authorized data and compatible dependencies

Use a clean extracted source-only archive of the exact base commit above. For an existing clone, create an absent/empty BASE directory first and use the explicit commit (not HEAD): git archive 36b66bd1ab6ca5f67362d2c3947f849cc694de15 | tar -x -C "$BASE". The base verifier rejects additional files and .git metadata.

Let BASE, ADD, ASSETS, BUILD, STOCK and RUN be absolute paths to the base archive, this addendum, authorized assets root, a fresh base binary build, a fresh stock binary build and an absent run directory respectively. Prepare prerequisites and authorized source assets as described by the base README, including the exact public M7 URLs, size/hash gates, and pinned Center Finder axis derivation. Do not execute the base README build command separately: the block below performs it exactly once. Python 3.11 or later is required (hashlib.file_digest), with NumPy and libblosc; use a compatible Linux x86-64 GCC/OpenMP environment with the exact SONAMEs in build scripts, particularly libzip.so.5, libtiff.so.6, libjson-c.so.5 and libpng16.so.16. The cited Debian packages are historical build evidence, not an instruction to install unverified packages. No source download or replacement is performed by this addendum. Source-data rights remain separate; this code does not grant data rights. Use legitimate installed distribution headers and runtime libraries. On the observed host the development package version/hash receipt is supplied for reproducibility; no binaries, header content or package bytes are distributed.

    # Exact base archive's five executables (unchanged).
    TRACE_INC=/usr/include LAYOUT_INC=/usr/include bash "$BASE/tools/build.sh" "$BUILD"
    # Separate stock executable, with matching compiler flags and pinned source.
    python -B "$ADD/build_stock.py" --package "$BASE" --trace-inc /usr/include --new-build "$STOCK"
    # Prepare all three frozen panels using base verification + addendum-specific baseline and stock build receipt.
    python -B "$ADD/prepare_pristine.py" --package "$BASE" --assets "$ASSETS" --build "$BUILD" --stock-build "$STOCK" --new-run "$RUN" --mode new-rebuild
    # Each run is fresh, no resumption or retuning. Archive private outputs, never share them automatically.
    (cd "$RUN" && OMP_NUM_THREADS=1 OMP_DYNAMIC=false OPENBLAS_NUM_THREADS=1 STITCH_GPU=0 STITCH_TIMES=1 python -B run_pristine.py)
    python -B "$ADD/verify_pristine.py" --run "$RUN"

With identical historical executable bytes, --mode strict-historical-binaries checks all six executable hashes. Otherwise new-rebuild records actual binaries and requires historical output equality before interpretation. Both modes stop on mismatch; incomplete or mismatched runs have no speed claim. Preserve failures and don't alter frozen configurations after observing outputs. The addendum's verifier independently checks raw private content hashes, exact historic logical equality and job timing/log identity. Fresh directories and inherited local memory/disk/timeout guards remain in force (see released README). No cloud deployment, device kernels, new model, data redistribution, external validation, community use, or prize authorization is asserted.

## Optional one-pair usability check (not a benchmark)

Use a separate, newly prepared RUN directory from the commands above. Instead of the full workflow command, select exactly one of the fixed panel tags; for the verified V2 smoke example:

    (cd "$RUN" && OMP_NUM_THREADS=1 OMP_DYNAMIC=false OPENBLAS_NUM_THREADS=1 STITCH_GPU=0 STITCH_TIMES=1 python -B run_pristine.py --smoke-panel 125_z8736_w080)
    python -B "$ADD/verify_pristine.py" --run "$RUN" --smoke-panel 125_z8736_w080

The smoke verifier checks complete historical and paired output equality plus all per-run job receipts; it emits no timing comparison. Use a fresh RUN for the full three-panel benchmark, never reuse the smoke directory.

## Licensing

Code and addendum use the same MIT notices as the public base release; underlying HerculeX source stays attributed to Adam Betka. This package contains only authored code, documentation, public-hash provenance and summarized timings/checksums. It excludes CT/M7 data, mesh files, raw coordinates or axes, checkpoints, raw predictions, original private command/log receipts, and executable binaries.

