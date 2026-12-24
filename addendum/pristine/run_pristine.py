"""Execute all three fixed panels, six configs each, two counterbalanced paired repeats.
Retain every output; stop on first mismatch. No retuning/reselection or resumption.
"""
import argparse,json,pathlib
from pristine_workflow import *

EXPECTED_COUNTS={'841_b':635,'125_z8736_w080':873,'125_z9344_w080':1300}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--smoke-panel',choices=tuple(EXPECTED_COUNTS),help='One frozen panel, one stock/early pair; usability only, no timing claim.')
    opt=ap.parse_args()
    assert F['comparison_id']=='pristine-trace-six-config-v1'
    prep=json.loads((D/'PRISTINE_PREPARE_RECEIPT.json').read_text())
    assert file_h(D/'frozen.json')==prep['pristine_frozen_sha256']
    ledger_path=D/'historical_fingerprints.json'
    assert file_h(ledger_path)==prep['historical_ledger_sha256']
    for n,h in prep['harness_sha256'].items():assert file_h(D/n)==h
    ledger=json.loads(ledger_path.read_text())
    reference={p['tag']:{k:v['sha256'] if 'sha256' in v else {x['name']:x['sha256'] for x in v['members']} for k,v in p['fingerprints'].items()} for p in ledger['panels']}
    assert set(reference)==set(EXPECTED_COUNTS)
    assert [r['tag'] for r in F['roster']]==['841_b','125_z8736_w080','125_z9344_w080']
    assert F['run_order']==[[0,'stock'],[0,'early'],[1,'early'],[1,'stock']]
    partial=D/('smoke_partial.json' if opt.smoke_panel else 'summary_partial.json')
    final=D/('smoke_summary.json' if opt.smoke_panel else 'summary.json')
    assert not partial.exists() and not final.exists()
    selected=[r for r in F['roster'] if r['tag']==opt.smoke_panel] if opt.smoke_panel else F['roster']
    run_order=F['run_order'][:2] if opt.smoke_panel else F['run_order']
    summary={'frozen':F,'panels':[],'smoke_panel':opt.smoke_panel}
    for row in selected:
        assert FREE()>200*1024**2
        tag=row['tag']; hist=reference[tag]; assert len(hist)==EXPECTED_COUNTS[tag]
        q=D/tag; q.mkdir(exist_ok=False); zp=q/'private_lossless_payload.zip'
        panel={'row':row,'runs':[]};summary['panels'].append(panel); first=None
        for rep,arm in run_order:
            out,r=complete_arm(row,arm,rep,q)
            fp=logical(r['output_fingerprints'])
            if first is None:first=fp
            r['historical_mismatches']=[k for k in sorted(set(fp)|set(hist)) if fp.get(k)!=hist.get(k)]
            r['paired_logical_mismatches']=[k for k in sorted(set(fp)|set(first)) if fp.get(k)!=first.get(k)]
            panel['runs'].append(r)
            partial.write_text(json.dumps(summary,indent=2))
            for s in r['source_receipts']:
                p=pathlib.Path(s['path']); assert file_h(p)==s['npy_sha'];p.unlink()
            preserve_and_remove(out,zp)
            print(tag,arm,rep,r['CPU'],r['wall'],'historical mismatches',len(r['historical_mismatches']),'paired mismatches',len(r['paired_logical_mismatches']),flush=True)
            if r['historical_mismatches'] or r['paired_logical_mismatches']:
                print('STOP: exact parity not established; no speed claim.',flush=True)
                raise SystemExit(3)
        panel['private_lossless_payload_sha']=file_h(zp)
        panel['complete']=True
        partial.write_text(json.dumps(summary,indent=2))
    final.write_text(json.dumps(summary,indent=2))

if __name__=='__main__':main()
