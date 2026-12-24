#!/usr/bin/env python3
import argparse, hashlib, json, math, os, pathlib
def H(b):
    return hashlib.sha256(b).hexdigest()

EXPECTED = {
    "841": {
        "scroll":"PHerc0841","scan":"20250821151531","pitch":9.366,
        "raw_bytes":26358,"raw_sha":"620acc135a2bbe70ead9d942389a59f2008674a58deb3543b280332a14896f2b","points":261,
        "trace_bytes":5382,"trace_sha":"7dc12c76983a5cdeb3dde0418bfcbfd8874855f6b7ff22123585df7e7737de0d",
        "layout_bytes":5365,"layout_sha":"77c96be179a36b04b803202b9f9a8f10620075ae5f88521fca8a42da8b89bbeb"
    },
    "125": {
        "scroll":"PHerc0125","scan":"20250821151825","pitch":9.362,
        "raw_bytes":18360,"raw_sha":"56b1556688fa9a700c9ff639dc496cdca1801966d3401656af3ffec15b41759a","points":289,
        "trace_bytes":8229,"trace_sha":"d8ef56d04a08c7094a4681ea90ee24f6b262a2fe6e72fd6f8259598fe33a40c7",
        "layout_bytes":8212,"layout_sha":"946837c5a0a577487bf01f9559e2279e73a85fffcac7a67297b34e33d7d70954"
    }
}

def derive(key, raw):
    e=EXPECTED[key]
    if len(raw)!=e["raw_bytes"] or H(raw)!=e["raw_sha"]:
        raise ValueError(f"{key}: exact historical raw axis bytes required; do not substitute")
    j=json.loads(raw)
    m=j["metadata"]
    if not m["source_volume"].startswith(e["scroll"]+"/volumes/"+e["scan"]+"-") or m["voxelsize_um"]!=e["pitch"]:
        raise ValueError(f"{key}: mismatched scan/pitch")
    p=j["control_points"]
    if len(p)!=e["points"]:
        raise ValueError(f"{key}: mismatched control-point count")
    # Preserve original JSON number type/value and row order, XYZ->ZXY. No cast, sort or rounding.
    x=[[v["z"],v["x"],v["y"]] for v in p]
    if not all(type(t) in (int,float) and math.isfinite(t) for v in x for t in v):
        raise ValueError(f"{key}: non-finite/non-numeric point")
    if not all(x[i][0]<x[i+1][0] for i in range(len(x)-1)):
        raise ValueError(f"{key}: z must already increase strictly")
    # Exact historical default Python JSON serialization, no newline.
    trace=json.dumps({"knots_z_x_y":x}).encode("utf-8")
    layout=json.dumps(x).encode("utf-8")
    if len(trace)!=e["trace_bytes"] or H(trace)!=e["trace_sha"]:
        raise ValueError(f"{key}: trace output hash mismatch")
    if len(layout)!=e["layout_bytes"] or H(layout)!=e["layout_sha"]:
        raise ValueError(f"{key}: layout output hash mismatch")
    return {e["trace_sha"]+".json":trace,e["layout_sha"]+".json":layout}

def main():
    p=argparse.ArgumentParser(description="Derive exact historical trace/layout axes from user-authorized supplied raw bytes; no download or rights grant.")
    p.add_argument("--raw-841",required=True)
    p.add_argument("--raw-125",required=True)
    p.add_argument("--new-axis-dir",required=True,help="New absent authorized local output directory, parent already exists")
    a=p.parse_args()
    os.umask(0o077)
    out={}
    for key,src in (("841",a.raw_841),("125",a.raw_125)):
        f=pathlib.Path(src)
        if not f.is_file():
            raise ValueError(f"{key}: authorized local raw input absent")
        for name,data in derive(key,f.read_bytes()).items():
            if name in out:
                raise ValueError("duplicate output name")
            out[name]=data
    if len(out)!=4:
        raise ValueError("expected exactly four outputs")
    d=pathlib.Path(a.new_axis_dir).absolute()
    if os.path.lexists(d) or not d.parent.is_dir():
        raise ValueError("output must be an absent directory with an existing authorized parent")
    # No output creation until BOTH inputs and all FOUR outputs matched exact expected bytes.
    d.mkdir(mode=0o700,exist_ok=False)
    for name,data in sorted(out.items()):
        f=d/name
        with f.open("xb") as w:
            w.write(data)
        if H(f.read_bytes())!=name.removesuffix(".json"):
            raise IOError("post-write hash mismatch; stop, preserve evidence, no overwrite")
    if {v.name for v in d.iterdir()}!=set(out):
        raise IOError("unexpected output member; stop")
    print(json.dumps({"scope":"authorized local conversion only; no download/no rights grant","verified_outputs":[{"name":name,"bytes":len(data),"sha256":H(data)} for name,data in sorted(out.items())]},indent=2))

if __name__=="__main__":
    main()
