#!/usr/bin/env python3
"""Experimental local M7-only sweep sidecar for HerculeX c1fe85f.
No writes to stock work/sets or stock cache signatures. No downloads.
"""
import argparse
import hashlib
import json
import math
import os
import pathlib
import re
import shutil
import signal
import struct
import subprocess
import sys

import numpy as np


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text())


def put(path, obj):
    with path.open("x") as f:
        json.dump(obj, f, indent=2, allow_nan=False)
        f.write("\n")


def numeric(x, lo, hi):
    return type(x) in (float, int) and math.isfinite(x) and lo <= x <= hi


def plan_ok(plan):
    if not isinstance(plan, list) or not 1 <= len(plan) <= 16:
        raise ValueError("invalid group count")
    count = 0
    for g in plan:
        if not isinstance(g, dict) or set(g) != {"patch_r", "bridge", "skip_cost", "branches"}:
            raise ValueError("explicit patch_r, bridge, skip_cost, branches required")
        if not all(numeric(g[k], lo, hi) for k, lo, hi in
                   [("patch_r", 1, 8), ("bridge", 1, 128), ("skip_cost", 0, 1)]):
            raise ValueError("bad group settings")
        if not isinstance(g["branches"], list) or not 1 <= len(g["branches"]) <= 16:
            raise ValueError("bad branch count")
        for b in g["branches"]:
            if (not isinstance(b, dict) or set(b) != {"min_votes"} or
                type(b["min_votes"]) is not int or not 1 <= b["min_votes"] <= 8):
                raise ValueError("explicit min_votes in [1,8] required")
        count += len(g["branches"])
    if count > 64:
        raise ValueError("too many branches")


def graph_counts(path):
    with path.open("rb") as f:
        n, k = struct.unpack("=qq", f.read(16))
    if not 0 <= k <= n or path.stat().st_size != 16 + n * 64:
        raise ValueError(f"incomplete graph: {path}")
    return n, k


def headroom(path):
    available = int(next(line.split()[1] for line in pathlib.Path("/proc/meminfo").read_text().splitlines()
                         if line.startswith("MemAvailable:")))
    if available < 1650000 or shutil.disk_usage(path).free < 125 * 1024**2:
        raise RuntimeError("local pilot resource guard: insufficient available memory or disk")


def run(cmd, log, timeout):
    with log.open("xb") as f:
        p = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT,
                             env={**os.environ, "OMP_NUM_THREADS": "1",
                                  "OMP_DYNAMIC": "false", "OPENBLAS_NUM_THREADS": "1"},
                             start_new_session=True)
        try:
            code = p.wait(timeout=timeout)
            if code:
                raise RuntimeError(f"trace exit {code}; see {log}")
        finally:
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGTERM)
                try:
                    p.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    os.killpg(p.pid, signal.SIGKILL)
                    p.wait()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--work", type=pathlib.Path, required=True, help="existing upstream M7 plan; read only")
    p.add_argument("--slabs", type=pathlib.Path, required=True, help="authorized prepared <unit.name>.npy files")
    p.add_argument("--early", type=pathlib.Path, required=True, help="separately built Linux CPU-only early binary")
    p.add_argument("--plan", type=pathlib.Path, required=True)
    p.add_argument("--new-out", type=pathlib.Path, required=True, help="fresh sibling directory; not within work")
    p.add_argument("--min-nodes", type=int, default=200, help="explicit trace minimum node count; upstream unit default 200")
    p.add_argument("--tile-z", type=int, default=128)
    p.add_argument("--tile-yx", type=int, default=160)
    p.add_argument("--timeout", type=int, default=120)
    p.add_argument("names", nargs="+", help="explicit unit names only")
    a = p.parse_args()
    if not sys.platform.startswith("linux") or os.getenv("UNROLL_ANCHOR") == "1":
        raise ValueError("Linux only; no anchor mode")
    if os.getenv("UNROLL_MODE", "m7") != "m7" or os.getenv("UNROLL_M7_SOURCE", "published") != "published":
        raise ValueError("only preprepared published M7 input")
    if os.getenv("UNROLL_TRACE_ARGS"):
        raise ValueError("stock trace args not silently inherited; unset them")
    if not (8 <= a.tile_z <= 512 and 8 <= a.tile_yx <= 1024 and a.timeout > 0 and 1 <= a.min_nodes <= 1000000):
        raise ValueError("bad tile or timeout")
    work, slabs, early, source_plan = (x.resolve(strict=True) for x in
                                      (a.work, a.slabs, a.early, a.plan))
    out = a.new_out.resolve()
    if out == work or work in out.parents or out == slabs or slabs in out.parents or out.exists():
        raise ValueError("choose fresh output outside work and slab directory")
    if not early.is_file() or not os.access(early, os.X_OK):
        raise ValueError("invalid early binary")
    axis, scanfile, unitfile = (work / n for n in ("axis.json", "scan.json", "units_plan.json"))
    cfg, units, plan = read(scanfile), read(unitfile), read(source_plan)
    plan_ok(plan)
    if type(cfg["curl"]) is not int or cfg["curl"] not in (-1, 1) or not numeric(cfg["voxel_um"], 0.001, 1000):
        raise ValueError("invalid curl or voxel size")
    for k in ("scroll", "scan"):
        if not isinstance(cfg[k], str) or not cfg[k] or "\x00" in cfg[k]:
            raise ValueError("invalid scan/scroll")
    by_name = {u["name"]: u for u in units}
    names = list(dict.fromkeys(a.names))
    if len(by_name) != len(units) or len(names) != len(a.names):
        raise ValueError("duplicate unit")
    rows = []
    for name in names:
        if name not in by_name or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", name):
            raise ValueError("invalid unit")
        u = by_name[name]
        bounds = [(u[k+"0"], u[k+"1"]) for k in "zyx"]
        if any(type(lo) is not int or type(hi) is not int or not 0 <= lo < hi for lo, hi in bounds):
            raise ValueError("invalid box")
        path = (slabs / (name+".npy")).resolve(strict=True)
        if slabs not in path.parents or not path.is_file():
            raise ValueError("invalid slab path")
        slab = np.load(path, mmap_mode="r", allow_pickle=False)
        shape = tuple(hi-lo for lo, hi in bounds)
        if slab.nbytes > 32*1024**2:
            raise ValueError("pilot supports only local slabs <=32 MiB; full-scroll scale unvalidated")
        if slab.dtype != np.uint8 or slab.shape != shape or not slab.flags.c_contiguous:
            raise ValueError("need C-contiguous uint8 ZYX matching upstream plan")
        del slab
        rows.append((name, path, bounds))
    initial = {str(f): sha(f) for f in [early, axis, scanfile, unitfile, source_plan, *(r[1] for r in rows)]}
    headroom(out.parent)
    out.mkdir(mode=0o700)
    # Copy the small plan before invocation; stock config/cache never touched.
    planfile = out / "plan.json"
    put(planfile, plan)
    for name in ("raw", "variants", "logs"):
        (out/name).mkdir()
    variants = []
    for gi, group in enumerate(plan):
        for bi, branch in enumerate(group["branches"]):
            d = out/"variants"/f"{gi:03d}-{bi:03d}"
            (d/"graphs").mkdir(parents=True)
            (d/"units").mkdir()
            variants.append((gi, bi, d, {**{k:v for k,v in group.items() if k != "branches"}, **branch}, []))
    jobs = []
    for name, slab, bounds in rows:
        headroom(out)
        stage = out/"raw"/name
        cmd = [str(early), "--surface", str(slab), "--axis", str(axis),
               "--box", ",".join(f"{lo}:{hi}" for lo, hi in bounds), "--curl", str(cfg["curl"]),
               "--stride", "8", "--voxel", str(cfg["voxel_um"]), "--min-nodes", str(a.min_nodes),
               "--sample", cfg["scroll"], "--scan", cfg["scan"], "--tile-z", str(a.tile_z),
               "--tile-yx", str(a.tile_yx), "--draw-jobs", "1", "--no-device", "--skip-emit",
               "--out", str(stage), "--cpu-early-branch-plan", str(planfile)]
        run(cmd, out/"logs"/(name+".log"), a.timeout)
        jobs.append(cmd)
        for gi, bi, d, settings, rr in variants:
            arm = stage/f"group-{gi:03d}"/f"branch-{bi:03d}"
            source = arm/"graph"/"surfels.bin"
            n, k = graph_counts(source)
            record = read(arm/"record.json")
            if not isinstance(record, dict) or "prediction_method" in record:
                raise ValueError("unexpected record; refuse to impersonate stock cache")
            g, u = d/"graphs"/name, d/"units"/name
            g.mkdir(); u.mkdir()
            shutil.copyfile(source, g/"surfels.bin")
            shutil.copyfile(arm/"record.json", u/"record.json")
            rr.append({"name": name, "n": n, "k": k, "z0": bounds[0][0], "z1": bounds[0][1],
                       "graph_sha256": sha(g/"surfels.bin"), "record_sha256": sha(u/"record.json")})
    if any(sha(pathlib.Path(f)) != h for f, h in initial.items()):
        raise ValueError("input changed during sweep")
    output_rows = []
    for gi, bi, d, settings, rr in variants:
        args = []
        for r in rr:
            if r["n"]:
                args += ["--unit", f"{d/'graphs'/r['name']}:{r['z0']}:{r['z1']}"]
        put(d/"stitch_args.json", {"args": args, "settings": settings, "units": rr,
                                   "scope": "graph interface only; add actual stock stitch mask/axis/options"})
        output_rows.append({"variant": d.name, "settings": settings, "units": rr})
    put(out/"COMPLETE.json", {"scope": "local M7 CPU sweep, not stock cache; selected units only",
                              "source_sha256": initial, "selected": names, "full_plan_units": len(units),
                              "jobs": jobs, "variants": output_rows})


if __name__ == "__main__":
    main()
