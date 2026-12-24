# HerculeX exact local CPU sweeps — consolidated source-only addendum

The public base main [commit 36b66bd1](https://github.com/andreaenea0/herculex-exact-cpu-sweeps/tree/36b66bd1ab6ca5f67362d2c3947f849cc694de15) and its manifest remain immutable. This is an additive branch/directory, distributed as a separate sibling source-only archive; it does not replace the base manifest or add an upstream-supported feature. Export the exact base commit separately for reproducibility. Based on exact [HerculeX upstream c1fe85f](https://github.com/adambetka2/herculex/commit/c1fe85f73371fb6f9c4eab254bbe1e91dc6d7f5b). Historical receipts and preserved component READMEs describe the status at their original review time.

## Evidence and limits

| Evidence | Actual demonstrated scope |
|---|---|
| Public base (primary) | Three completed same-host fixed six-configuration sweep experiments, **1.80–2.11× CPU** versus stronger prior local late-batch composite, exact outputs. |
| Separate pristine trace comparator | 12 workflows, 144 graphs, 72 layout outputs, 228 child jobs; same frozen three-panel roster and same accelerated stitch/stock layout in both arms. One pristine trace invocation per configuration per unit vs single staged invocation per unit; pooled CPU 210.060→38.976s (**5.390×**), wall 190.341→36.555s (5.207×). Not an untouched full upstream comparison. |
| V2 benchmark wrapper | One fixed PH125 panel, stock→early pair, actual usability check. 1,746 logical comparisons, 38 child receipts, 648 raw payload members checked, no mismatches. **Not a new timing experiment**; full V2 wrapper three-panel/reverse pair not rerun. |
| Native experimental fixture (historical V2) | Exact pinned shell route with only path lookup stubbed; actual early trace, two unmasked archived local slabs, explicit min_nodes=48; 12/12 raw graph and 12/12 logical record hashes match, two staged invocations, stock paths/sentinels unchanged. No real planner/mask, stitch or timing evidence. Normal real min_nodes=200 route distinct. |
| V3 native path hardening | 32 synthetic refusal cases and two valid preflight-only controls; no outside content reads, children or output creation. Historical V2 real unmasked fixture and synthetic routing receipts unchanged; V3 unmasked fixture not rerun. Separate actual normal V3/default200 proof below. |
| Whole-mask helper | Synthetic genuine complete nontrivial CT mask: six exact branches / 90 logical files / 12 TIFF pieces per arm versus direct stock stitch. Source-kind and corrupt-mask negative tests passed. |
| Actual partial-plane downstream proof | One fixed two-unit local PH125 fixture with 12 complete XY L4 planes, 8 exact CT source chunks; 24 graph payloads, all 135,468 potential lookups/124,710 active within verified support, no outside/unsupported. 12 actual pristine stock stitch invocations, 335 paired logical files, 47 piece TIFFs per arm. Temporary global-shape sentinel carrier is **not a whole real mask**, not distributed or an admissible helper input. |
| Actual complete real whole L4 mask + bounded normal V3/default200 route | **PASS, separate actual experiment.** Full official source admission 98 present measured raw objects +177 listed-absent format fill; recomputed stock CT mask depth0, 74,430,477 true cells. Two actual staged trace calls vs 12 independent pristine traces, all 12 raw graphs and canonical records exactly match (seconds excluded); every graph nonempty, stock isolation sentinels unchanged. Six actual pristine stock stitch trees per arm match all 342 paired logical files; both emit 48 pieces summed across six alternatives, **not unique area**. Two explicit bounded local boxes, not the native 36-unit whole-scan plan. Native path lookup only stubbed; no timing, layout, full pipeline or external adoption claim. |

No single-configuration, GPU, full-scroll, anatomy/ink, increased accepted area, external adoption, prize authorization or prize-outcome claim. Neither snippets nor separate receipts turn a local source-equivalent experiment into a production pipeline. The released base primary comparator stays the main claim.

## Layout

- pristine/: exact V2 comparison scripts and detailed README; actual comparison and wrapper-smoke receipts; base source unchanged.
- native/: current V3 opt-in local dispatcher and sidecar, one shell patch, reviewable V2→V3 hardening delta, synthetic test harnesses and historical private-fixture replay code. No duplicate V2 dispatcher source.
- mask/: unchanged verified whole-mask helper and synthetic test; incomplete source-receipt template deliberately fails until completed from actual independent source evidence.
- evidence/: data-free receipt summaries and original receipt digests. Native V2 real-fixture evidence is not V3 scientific proof. Partial-plane evidence is deliberately summarized; no acquisition scripts or sentinel carrier.
- tools/: read-only archive hash verifier and optional completion-marker binding check; packaging guard only, no scientific model or acquisition.

## 1. Prepare exact local prerequisites

You supply separate absolute paths ADD (this clean archive), BASE_CLONE (existing base repository), BASE (clean extracted *exact base commit*), UP (unmodified exact upstream checkout), ASSETS (independently authorized frozen source chunks and derived axis files), BUILD/STOCK/RUN/TEST (fresh, absent outputs). Do not point BASE inside ADD or place ADD inside BASE. In an existing base repository clone, export only the base revision, not latest HEAD:

    mkdir "$BASE" && git -C "$BASE_CLONE" archive 36b66bd1ab6ca5f67362d2c3947f849cc694de15 | tar -x -C "$BASE"

UP is an independent, legitimate existing checkout; verify the exact commit before patching:

    test "$(git -C "$UP" rev-parse HEAD)" = c1fe85f73371fb6f9c4eab254bbe1e91dc6d7f5b
    python3 -B "$ADD/tools/verify_addendum.py" --base "$BASE" --upstream "$UP"

Linux x86-64 CPU, Python >=3.11, NumPy/SciPy, GCC/OpenMP, libblosc and legitimate compatible headers/libraries as documented by base and pristine README. Use compatible local stock binaries and inspect hashes, no downloaded executables. Exact output equality is a separate gate; no assumption cross-host timings or bit-identical builds. No network calls are made automatically by this addendum. Missing assets or prerequisites stop; do not silently substitute.

**Not included:** raw CT/M7 volumes, axes/mesh/coordinate arrays, models, scan predictions, binaries, private raw proof packages, old private command/log receipts. Base fixture pointers describe exact publicly referenced M7 chunk and axis sources; acquire only if rights allow. Private native actual fixture replay additionally requires existing archived-real receipt/slabs, full private benchmark root, exact upstream tarball (historical SHA checked), not supplied; cannot be reproduced from this addendum alone. Whole-mask route requires independently authorized complete L4 cache, standard planner mask and prepared local slabs; not supplied.

## 2. Pristine benchmark (separate comparator)

See pristine/README.md for base source constraints, precise build/compiler and asset derivation. That preserved historical standalone README uses ADD to mean the pristine subdirectory (define PRISTINE_ADD="$ADD/pristine" and substitute it for its ADD); in the consolidated commands here ADD means the archive root. No source acquisition by wrapper.

Dry build command prints pinned compiler command only (no compile):

    python3 -B "$ADD/pristine/build_stock.py" --package "$BASE" --trace-inc /usr/include --new-build "$STOCK" --dry-run

Once authorized assets and compatible installed headers exist, fresh exact local build/prepare/smoke workflow (one shell command sequence):

    TRACE_INC=/usr/include LAYOUT_INC=/usr/include bash "$BASE/tools/build.sh" "$BUILD" && \
      python3 -B "$ADD/pristine/build_stock.py" --package "$BASE" --trace-inc /usr/include --new-build "$STOCK" && \
      python3 -B "$ADD/pristine/prepare_pristine.py" --package "$BASE" --assets "$ASSETS" --build "$BUILD" --stock-build "$STOCK" --new-run "$RUN" --mode new-rebuild && \
      (cd "$RUN" && OMP_NUM_THREADS=1 OMP_DYNAMIC=false OPENBLAS_NUM_THREADS=1 STITCH_GPU=0 STITCH_TIMES=1 python3 -B run_pristine.py --smoke-panel 125_z8736_w080) && \
      python3 -B "$ADD/pristine/verify_pristine.py" --run "$RUN" --smoke-panel 125_z8736_w080

For a full three-panel benchmark, use a **new freshly prepared RUN** instead and omit both smoke flags; do not reuse existing output, change fixture roster, or turn the smoke result into timing evidence. Use --mode strict-historical-binaries only when all six exact historical executable digests match. Keep generated outputs/private logs private. Base source remains immutable.

## 3. Native local sweep reviewer route (opt-in)

Before touching a disposable local exact UP checkout, synthetic path/roster check (new TEST directory):

    python3 -B "$ADD/native/test_roster_preflight.py" --new-test "$TEST"

Additional synthetic routing test can run on a *separate* fresh directory with pristine UP, stub stock/sidecar, no scientific trace:

    python3 -B "$ADD/native/test_routing.py" --upstream "$UP/unroll" --new-test "$OTHER_TEST"

Historical 23 default routing checks are V2 receipts. New V3 path preflight tests and separate bounded actual normal/default200 experiment were completed. The old unmasked experimental fixture at 48 nodes was not rerun with V3.

For a disposable local exact UP checkout, install after verify:

    (cd "$UP" && patch --dry-run -p1 < "$ADD/native/pipeline_trace_sweep.patch" && patch --batch -p1 < "$ADD/native/pipeline_trace_sweep.patch" && cp "$ADD/native/sweep_dispatch.py" "$ADD/native/sweep_units.py" unroll/)

This sole shell patch introduces only an explicit trace --sweep route, not a replacement stock trace/cache. Keep ordinary planner and default min_nodes=200. The V3 dispatcher validates entire selected unit lexical roster and contained regular slab paths before reading/hashing files, then checks the entire planned membership and shape/resource cap before fixture receipt digest access. No automatic source fetching, splitting or filling. A selected existing planned unit may exceed 32 MiB uint8 cap: refuse it. Use valid local WORK with scan.json, units_plan.json, axis and genuine papyrus_mask_L4.npz; local SLABS from authorized exact stock fetch path, BUILD/early separately built outside stock runtime, and an absent WORK-sweep-TAG sibling OUT. A genuine ordinary native sweep:

    (cd "$UP" && UNROLL_WORK="$WORK" ./run.sh unroll --mode m7 "$SCROLL" "$SCAN" trace --sweep --slabs "$SLABS" --early "$BUILD/early" --plan "$BASE/fixture/early_plan.json" --new-out "$OUT" "$UNIT1" "$UNIT2")

Use the exact upstream defaults for path lookup and work/cache; both COMPLETE.json and PIPELINE_SWEEP_COMPLETE.json required before proceeding. No stock stitch is automatically redirected. The source/native digest relationship is not independently authenticated by dispatcher: exact local file hashes are checked, source provenance needs separate evidence. Historical private experimental-fixture mode is explicitly unmasked min_nodes=48, rejected as ordinary planner mode. Its source-to-native-to-NPY bytes were independently decoded and hash-checked in the actual **V2** experiment. For historical replay the private-input archives are not included; use exact immutable historical V2 package and actual archived B, ARCH, UP, TARBALL, absent NEW_TEST. A prospective V3 private replay can invoke native/test_real_fixture_route.py with those independently accessible archives, but no V3 replay of the unmasked 48-node experiment is reported in this addendum; do not claim a standalone reproducer. The bounded genuine normal/default200 V3 result is distinct from this experimental fixture.

## 4. Whole-mask helper (separate downstream review)

Do not pass the partial-plane sentinel carrier or experimental unmasked fixture to the helper. It needs complete global L4 source cache ct_L4.npy (or exact M7 fallback), genuine upstream mask .npz and .u8, stock plan/scan/axis, verified source receipt, authorized pre-masked native slabs and a genuine complete ordinary sweep. Fill mask/SOURCE_RECEIPT_TEMPLATE.json only from actual complete source evidence; it deliberately defaults to complete_L4=false and invalid placeholders. The helper recomputes whole mask using exact upstream plan.py/fetch.py, verifies byte equality of packed/raw masks, verifies selected slab hashes and nonzero support, then graph/record bindings; source receipt provenance remains caller-declared. It is not a trusted source acquisition mechanism.

Provide a separate compatible pristine stock CPU stitch executable (not BASE's accelerated BUILD/stitch). Exact upstream stitch.c is shipped in BASE; source SHA c17513f7d5a2e599a544e6981f6fa03190cea37ac65e356d5a2e696a06c8bdd3, observed binary SHA 0d291d5d99d70a717573067a4558f747c63a622110fdf7f610716cc2c01d7a49. Use a legitimate CPU-native upstream build and verify actual binary digest rather than assuming byte equality; the observed benchmark binary is not distributed. The input complete native route must be verified before running the unchanged helper:

    python3 -B "$ADD/tools/check_native_complete.py" --sweep "$OUT" --work "$WORK" && \
      python3 -B "$ADD/mask/masked_stitch.py" --work "$WORK" --slabs "$SLABS" --sweep "$OUT" --upstream-plan "$UP/unroll/plan.py" --source-receipt "$SOURCE_RECEIPT" --stock-stitch "$PRISTINE_STITCH" --stock-stitch-sha256 "$EXPECTED_STITCH_SHA" --new-out "$MASKED_RESULTS"

Here check_native_complete.py checks only completion-marker identity, ordinary route scope and packed mask binding; no acquisition, timing, or mask derivation. The unchanged helper then verifies the complete mask. This packaging gate was actually checked read-only on the completed normal route (PASS) and historical unmasked fixture (scope REJECT), as recorded in evidence/CONSOLIDATION_GUARD_RECEIPT.json; not itself a scientific result. Never distribute private generated output receipts, since they can contain caller paths and full original command logs.

Independent synthetic whole-mask test (requires compatible early + pristine stitch binary, exact upstream plan; generated data only and historical exact results in evidence/mask_synthetic_receipt.json):

    python3 -B "$ADD/mask/test_masked_synthetic.py" --new-test "$MASK_TEST" --early "$BUILD/early" --sidecar "$ADD/native/sweep_units.py" --stock-stitch "$PRISTINE_STITCH" --upstream-plan "$UP/unroll/plan.py"

Historical actual partial-plane stock stitch closure proves only the fixed access-bounded graphs under pinned source; no generic recipe for constructing a partial carrier is shipped. See scalar/hash-only evidence/mask_actual_partial_summary.json. Complete real mask/default200 proof is separately established for the explicitly bounded local two-unit plan; see evidence/full_normal_exact_receipt.json and the historical preregistered plan (its unmodified initial status is resolved by the execution note).

## 5. Separate historical full-real/default200 replay (private inputs required)

The included actual normal V3 experiment independently verified all 98 present raw CT L4 objects against the complete authoritative source listing and acquisition receipt, plus all 177 declared missing/fill keys, then recomputed the entire packed/raw mask (hashes in evidence/FULL_REAL_DEFAULT200_STATUS.json). Two already fixed archived local M7 slabs are exactly stock-masked; no new native nonzero cells were removed in this specific fixture. Normal route uses no fixture option/no min_nodes override (default200); pristine comparator explicit200 and identical flags. Whole-mask native stock stitch both arms and exact output tree equality, no timings. This is not a full native 36-unit planner run or independent adopter.

Historical replay uses unchanged native/prepare_normal.py and native/run_normal.py, from the exact successful route package. It does **not** download or build data. It requires the already existing authorized external/private inputs, which are absent from this source-only archive: B benchmark root (with exact stock and staged builds, original frozen panel and source fixture), ARCH archived real local slab fixture, *unmodified* UP/unroll and exact TARBALL, CT_META and CT_LISTING, full acquisition CT_FULL_RECEIPT, two retained chunk directories CT90 and CT8 (the new 90 and previously retained eight), full cached CT_CACHE, actual MASK_NPZ and MASK_U8, verified CT_SUMMARY and MASK_COMPLETE, observed PRISTINE_STITCH and a fresh NORMAL_RUN. All actual digests and source bindings are checked before any scientific execution. Do not mix the partial-plane sentinel or experimental min_nodes48 fixture into this route. Review-only setup and execution require explicit admission:

    python3 -B "$ADD/native/prepare_normal.py" --benchmark-root "$B" --archived-real "$ARCH" --upstream "$UP/unroll" --upstream-tgz "$TARBALL" --ct4-meta "$CT_META" --ct4-listing "$CT_LISTING" --full-source-receipt "$CT_FULL_RECEIPT" --ct4-raw-chunks "$CT90" --ct4-reused-chunks "$CT8" --ct4-cache "$CT_CACHE" --mask-npz "$MASK_NPZ" --mask-u8 "$MASK_U8" --source-summary "$CT_SUMMARY" --mask-complete "$MASK_COMPLETE" --stock-stitch "$PRISTINE_STITCH" --native-route-draft "$ADD/native" --new-workspace "$NORMAL_RUN" && \
      python3 -B "$ADD/native/run_normal.py" --workspace "$NORMAL_RUN" --execute-after-admission

These historical scripts reproduce the exact archived private experiment **only with those authorized prerequisites**; the archive contains no standalone source data/axis/stock binaries. Missing or changed inputs must stop. The complete-source admission, exact graph/record and file fingerprint evidence are in evidence/full_normal_*; no new timing comparison. The earlier synthetic helper and partial-plane closure remain distinct supporting checks.

## Credits and release boundary

MIT original modifications and standalone harness, unchanged LICENSE (Andrea Galesso original modifications only) and LICENSE.upstream (Adam Betka). Pinned official data references: Vesuvius Challenge / EduceLab; original base README credits Chase Hendrick, Scrolls Center Finder / SharpMeow/vesuvius-center-lines. Third-party scans and derived assets have separate terms (typically CC BY-NC 4.0); MIT code does not license data, system dependencies, coordinates or prize/commercial usage. This addendum contains only source/documentation, public known reference digests, scalar/hash results and sanitized proof summaries. No raw volumes, meshes, axes, weights, CT predictions, binary, credentials, private paths or confidential discovery. Keep independently authorized input assets and generated private outputs separate from source releases.
