"""Independently verify all recorded output hashes and exact log/time receipts. No workload execution."""
import argparse, collections, hashlib, io, json, math, pathlib, zipfile

H=lambda b:hashlib.sha256(b).hexdigest()
F=lambda p:hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
COUNTS={'841_b':635,'125_z8736_w080':873,'125_z9344_w080':1300}
ORDER=[(0,'stock'),(0,'early'),(1,'early'),(1,'stock')]

def audit_panel(row,runs,root,hist,payload_sha,frozen,expected_order=ORDER):
    tag=row['tag']
    assert [(r['rep'],r['arm']) for r in runs]==expected_order
    assert len(hist)==COUNTS[tag]
    zpath=root/'private_lossless_payload.zip';assert F(zpath)==payload_sha
    logs=root/'logs'
    totals=collections.defaultdict(float); all_raw=set(); downstream={}
    with zipfile.ZipFile(zpath) as z:
        names=z.namelist();assert len(names)==len(set(names)) and z.testzip() is None
        verified=set()
        for r in runs:
            assert r['historical_mismatches']==[] and r['paired_logical_mismatches']==[]
            prefix=f"{r['rep']}-{r['arm']}";observed={}
            for k,v in r['output_fingerprints'].items():
                n=v['raw_sha']
                if k.startswith('unit-') and k.endswith('.npy'):
                    assert n in {s['npy_sha'] for s in r['source_receipts']}
                    observed[k]=n;continue
                all_raw.add(n);b=z.read(n)
                if n not in verified:
                    assert H(b)==n;verified.add(n)
                if k.endswith('record.json'):
                    record=json.loads(b); seconds=record.pop('seconds')
                    h=H(json.dumps(record,sort_keys=True,separators=(',',':')).encode())
                    assert h==v['canonical_without_seconds'] and record==v['record'] and seconds==v['seconds']
                    observed[k]=h
                elif k.endswith('arc_table.npz'):
                    with zipfile.ZipFile(io.BytesIO(b)) as zz:
                        assert zz.namelist()==list(v['ordered_members'])
                        h={n:H(zz.read(n)) for n in zz.namelist()}
                    assert h==v['ordered_members'];observed[k]=h
                else:observed[k]=n
            assert observed==hist,(tag,prefix)
            counts=collections.Counter(j['category'] for j in r['jobs'])
            assert counts=={'trace':12 if r['arm']=='stock' else 2,'stitch':6,'layout':6}
            for cat in counts:
                files={x:F(x) for x in logs.glob(prefix+'-'+cat+'-*.time')}
                matched=set(); commands=[]
                for j in [j for j in r['jobs'] if j['category']==cat]:
                    cmd=j['command'];commands.append(cmd)
                    assert pathlib.Path(cmd[0]).name==({'trace':'stock_trace' if r['arm']=='stock' else 'early','stitch':'stitch','layout':'layout'}[cat])
                    options=frozen['trace_options']
                    if cat=='trace':
                        assert cmd[1:1+len(options)]==options
                        assert cmd[cmd.index('--axis')+1]==row['axis']
                        assert cmd[cmd.index('--sample')+1]==row['sample'] and cmd[cmd.index('--scan')+1]==row['scan']
                    candidates=[x for x,v in files.items() if x not in matched and v==j['timing_sha'] and F(x.with_suffix('.log'))==j['log_sha']]
                    assert candidates,(tag,prefix,cat);x=candidates[0];matched.add(x)
                    w,u,s,rss=map(float,x.read_text().split())
                    assert math.isclose(w,j['wall']) and math.isclose(u+s,j['CPU']) and int(rss)==j['ru_maxrss_KiB']
                    for metric in ('CPU','wall'):totals[r['arm'],cat+'_'+metric]+=j[metric]
                assert matched==set(files)
                if cat in ('stitch','layout'):
                    clean=[[s.replace('tmp-'+prefix,'TMP') for s in cmd] for cmd in commands]
                    assert downstream.setdefault(cat,clean)==clean
                if cat=='trace' and r['arm']=='stock':
                    combos=collections.Counter(tuple(cmd[cmd.index(a)+1] for a in ('--patch-r','--bridge','--skip-cost','--min-votes')) for cmd in commands)
                    assert combos==collections.Counter({(str(g['patch_r']),str(g['bridge']),str(g['skip_cost']),str(b['min_votes'])):2 for g in frozen['groups'] for b in g['branches']})
                elif cat=='trace':
                    assert all('--cpu-early-branch-plan' in cmd for cmd in commands)
            for metric in ('CPU','wall'):totals[r['arm'],metric]+=r[metric]
        assert all_raw==set(names)==verified
    p={'tag':tag,'historical_logical_files_per_run':len(hist),'runs':len(runs),'unique_payload_members_verified':len(all_raw),
       'jobs':sum(len(r['jobs']) for r in runs),
       'arms':{a:{k:v for (arm,k),v in totals.items() if arm==a} for a in ('stock','early')}}
    return p

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run', required=True)
    ap.add_argument('--smoke-panel',choices=tuple(COUNTS),help='Verify one prepared stock/early pair; do not score speed.')
    a=ap.parse_args();d=pathlib.Path(a.run).resolve(strict=True)
    s=json.loads((d/('smoke_summary.json' if a.smoke_panel else 'summary.json')).read_text())
    assert s.get('smoke_panel')==a.smoke_panel
    frozen=s['frozen']; assert frozen==json.loads((d/'frozen.json').read_text())
    prep=json.loads((d/'PRISTINE_PREPARE_RECEIPT.json').read_text())
    assert F(d/'frozen.json')==prep['pristine_frozen_sha256']
    ledger=d/'historical_fingerprints.json'; assert F(ledger)==prep['historical_ledger_sha256']
    for n,h in prep['harness_sha256'].items():assert F(d/n)==h
    hist={p['tag']:{k:v['sha256'] if 'sha256' in v else {x['name']:x['sha256'] for x in v['members']} for k,v in p['fingerprints'].items()} for p in json.loads(ledger.read_text())['panels']}
    expected_roster=[r for r in frozen['roster'] if r['tag']==a.smoke_panel] if a.smoke_panel else frozen['roster']
    assert [p['row']['tag'] for p in s['panels']]==([a.smoke_panel] if a.smoke_panel else list(COUNTS))
    assert [p['row'] for p in s['panels']]==expected_roster
    panels=[]
    for p in s['panels']:
        assert p['complete']
        row=p['row'];tag=row['tag']
        for src in row['source']:assert F(pathlib.Path(src['file']))==src['sha256']
        for k in ('axis','layout_axis'):assert F(pathlib.Path(row[k]))==row[k+'_sha']
        panels.append(audit_panel(row,p['runs'],d/tag,hist[tag],p['private_lossless_payload_sha'],frozen,expected_order=ORDER[:2] if a.smoke_panel else ORDER))
    if a.smoke_panel:
        result={'scope':'Wrapper usability check only; one fixed stock/early pair, no comparative timing result.',
                'smoke_panel':a.smoke_panel,'historical_and_paired_logical_parity':True,
                'runs':panels[0]['runs'],'historical_logical_files_per_run':panels[0]['historical_logical_files_per_run'],
                'unique_payload_members_verified':panels[0]['unique_payload_members_verified'],'jobs':panels[0]['jobs']}
        with (d/'VERIFIED_PRISTINE_SMOKE.json').open('x') as out:json.dump(result,out,indent=2)
        print(json.dumps(result,indent=2)); return
    arms={a:{metric:sum(p['arms'][a][metric] for p in panels) for metric in ('CPU','wall')} for a in ('stock','early')}
    result={'scope':frozen['scope'],'historical_and_paired_logical_parity':True,'panels':panels,'arms':arms,
            'speedups':{m:arms['stock'][m]/arms['early'][m] for m in ('CPU','wall')}}
    with (d/'VERIFIED_PRISTINE_SUMMARY.json').open('x') as out:json.dump(result,out,indent=2)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
