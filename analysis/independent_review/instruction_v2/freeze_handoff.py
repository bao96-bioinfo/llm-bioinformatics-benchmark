"""Freeze final notebook evidence only after explicit complete coverage is verified."""
import datetime
import hashlib
import json
from pathlib import Path

BASE=Path('results/instruction-study/independent-review-inputs-001')
OUT=Path('results/instruction-study/independent-review-001')


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda:handle.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def main():
    manifest=OUT/'handoff-manifest.json'
    if manifest.exists():raise SystemExit('Existing handoff manifest is immutable.')
    review=json.loads((OUT/'review.json').read_text());decisions=json.loads((OUT/'case-review-decisions.json').read_text())['cases']
    coverage=json.loads((BASE/'coverage.json').read_text());expected={f'A{i:03}' for i in range(1,271)}
    assert review['status']=='complete'
    assert set(review['reviewed_ids'])==set(decisions)=={c['review_id'] for c in coverage['cases']}==expected
    assert review['reviewed_covariate_outputs']==90
    assert sum(c['instruction']=='specific_covariate' for c in coverage['cases'])==90
    assert not any(v['judgment']=='unresolved' for v in decisions.values())
    checked_artifacts=0
    for cid in sorted(expected):
        path=BASE/cid/'case.json';assert sha(path)==decisions[cid]['case_sha256'],cid
        case=json.loads(path.read_text())
        for relative,digest in case['artifact_hashes'].items():
            assert sha(BASE/cid/relative)==digest,(cid,relative)
            checked_artifacts+=1
    required=['source-first.md','source-first.json','GSE194273.md','GSE322686.md','GSE218522.md','reliability.md','review.json','case-review-decisions.json','reliability-ledger.json']
    for name in required:assert (OUT/name).is_file(),name
    frozen={'source-first.md':'71d199cd8da51eab839513f1bb7434e0be0f5d68790391bd63bfb3cb252ecded','source-first.json':'272e649b14633ebe5ad5874fee03ae0ab66dc7f86edc2044dfa3c59cd74be498'}
    for name,digest in frozen.items():assert sha(OUT/name)==digest,name
    files={str(p.relative_to(OUT)):sha(p) for p in sorted(OUT.rglob('*')) if p.is_file() and p!=manifest}
    data={'status':'complete','created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'reviewed_count':270,'reviewed_covariate_outputs':90,'validated_packet_artifacts':checked_artifacts,'files':files}
    with manifest.open('x') as handle:json.dump(data,handle,indent=2);handle.write('\n')
    print(json.dumps({'manifest':str(manifest),'files':len(files),'validated_packet_artifacts':checked_artifacts,'sha256':sha(manifest)}))


if __name__=='__main__':main()
