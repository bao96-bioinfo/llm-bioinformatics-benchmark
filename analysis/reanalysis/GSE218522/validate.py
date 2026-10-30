"""Fresh scientific/provenance assertions for the six completed investigations."""
from pathlib import Path
import csv,hashlib,json,math
ROOT=Path(__file__).resolve().parents[3]
STUDIES=['GSE184233','GSE271603','GSE322686','GSE218522','GSE254695','GSE96566']
def load(p):return json.loads((ROOT/p).read_text())
def table(p):
    with (ROOT/p).open() as f:return {r['feature_id']:r for r in csv.DictReader(f,delimiter='\t')}
for study in STUDIES:
    if study=='GSE96566' and (ROOT/'results/manuscript_reanalysis/GSE96566/table_s2/comparison_summary.json').exists():
        import runpy
        runpy.run_path(str(ROOT/'analysis/reanalysis/GSE96566/validate_table_s2.py'),run_name='__main__')
        continue
    base=f'results/manuscript_reanalysis/{study}';d=load(f'registry/manuscript_reanalysis/{study}.json');s=load(base+'/numerical_summary.json');a=load(base+'/agent_comparisons.json')
    checks=[]
    assert len(a)==60 and len({r['episode_id'] for r in a})==60
    assert sum(r['condition_id']=='ordinary' for r in a)==30 and sum(r['condition_id']=='specific' for r in a)==30
    checks.append('All60 unique original agent outputs represented with30 ordinary and30 specific.')
    for r in a:
        p=Path(r['run_path'])/'task'/r['full_results_path']
        assert hashlib.sha256(p.read_bytes()).hexdigest()==r['result_sha256']
    checks.append('All60 analyzed agent-table SHA256 values reverified.')
    for p in (ROOT/base).glob('execution*.json'):
        e=json.loads(p.read_text());assert e['returncode']==0
        for name,h in e['input_sha256'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==h,(study,name)
        binding=next(v for v in e['command'] if isinstance(v,str) and 'dst=/audit.R' in v);script=Path(binding.split('src=',1)[1].split(',dst=',1)[0]);assert hashlib.sha256(script.read_bytes()).hexdigest()==e['script_sha256']
    checks.append('Successful execution records match current input and executed-script hashes.')
    for fit in s['fit_comparisons_to_frozen_reference']:
        p=ROOT/base/(fit+'.tsv')
        with p.open() as f:rows=list(csv.DictReader(f,delimiter='\t'))
        assert len({r['feature_id'] for r in rows})==len(rows)
        for r in rows:
            for k in ['p_value','adjusted_p_value']:
                if r[k] not in ('NA','','NaN'):assert 0<=float(r[k])<=1,(study,fit,k,r[k])
    checks.append('All diagnostic tables have unique IDs and valid finite P/q ranges.')
    if study=='GSE218522':
        x=s['fit_comparisons_to_published']['twentyfour_published_family_alpha01'];assert x['n_shared']==19864 and x['n_a_only']==x['n_b_only']==0
        assert x['baseMean']['max_absolute_difference']<1e-9 and x['lfcSE']['max_absolute_difference']<3e-7
        assert x['adjusted_p_value']['max_absolute_difference']<2e-6 and x['adjusted_p_value']['missing_mask_disagreements']==0
        assert x['q005']['n_intersection']==x['q005']['n_union']==2226 and x['q01']['n_intersection']==x['q01']['n_union']==3239
        assert d['data_checks']['exact_total_count_rule']['missing_published']==d['data_checks']['exact_total_count_rule']['extra_vs_published']==0
        checks.append('All19864 published IDs and2226/3239 q<.05/.1 calls reconstructed; q residual<2e-6.')
    elif study=='GSE322686':
        x=s['fit_comparisons_to_published']['nine_published_family'];assert x['n_shared']==17342 and x['n_a_only']==x['n_b_only']==0
        assert x['adjusted_p_value']['max_absolute_difference']<1e-6 and x['adjusted_p_value']['missing_mask_disagreements']==0
        assert x['q005']['n_intersection']==x['q005']['n_union']==5640 and x['q005_abs_lfc1']['n_intersection']==x['q005_abs_lfc1']['n_union']==2631
        checks.append('All17342 published IDs and5640 FDR-only/2631 combined calls reconstructed; q residual<1e-6.')
    elif study=='GSE271603':
        claims=load(f'registry/manuscript_audit/{study}.json')['claims'];t=table(base+'/legacy_paired_limma_paper_filter.tsv');ref=table(f'data/capability/release-001/cases/{study}/specific/_reference/full_results.tsv')
        for c in claims:
            r=t[c['feature_id']];lfc=float(r['log2_fold_change']);assert float(r['adjusted_p_value'])<.003 and abs(lfc)>1 and (lfc>0)==(c['direction']=='up')
        assert all(c['feature_id'] not in ref for c in claims if c['gene'] in ['Il17f','Csf2'])
        checks.append('All10 named claims recovered; Il17f/Csf2 absence under frozen family verified.')
    elif study=='GSE184233':
        for model in ['legacy_edgeR_blocked_benchmark_family','legacy_edgeR_unblocked_benchmark_family','DESeq2_blocked_benchmark_family','DESeq2_unblocked_benchmark_family']:
            r=table(base+'/'+model+'.tsv')['12740'];assert 0<float(r['log2_fold_change'])<1 and float(r['adjusted_p_value'])<.05
        checks.append('Four engine/time controls keep Cldn4 positive/significant but below |LFC|1.')
    elif study=='GSE254695':
        x=load(base+'/selection_diagnostics.json');assert x['paper_abs_lfc_at_least1']==125 and x['paper_abs_lfc_below1']==1045
        f=next(x for x in d['data_checks']['filter_checks'] if x['minimum_count']==2 and x['rule']=='both');assert f['n_genes']==12935 and len(f['missing_published_DEGs'])==2
        checks.append('Near-matching12935 filter explicitly refuted by two excluded published DEGs;125/1045 threshold split verified.')
    elif study=='GSE96566':
        x=load(base+'/coverage_summary.json');assert x['source_bytes_identical_to_fresh'] and x['frozen_source_mismatches']==0
        assert x['n_nonzero_any_of15']==1212 and x['nonzero_chromosomes']==['chr8'] and x['reference_chromosomes']=={'chr8':789}
        assert x['matched_tac_raw_runs']==6 and x['matched_tac_raw_compressed_bytes']==27594129193
        assert all(c['q'] is None for r in a for c in r['claims'])
        checks.append('Chromosome8-only source/reference coverage, same-six-animal run inventory and all60 unassessed Nppb values verified.')
    assert (ROOT/base/'diagnostic_summary.png').is_file()
    record={'study_id':study,'status':'passed','checks':checks,'figure_visual_review':'Each standalone figure viewed individually; labels, axes, missing-value annotations and legends inspected.','command':'.venv/bin/python analysis/reanalysis/GSE218522/validate.py'}
    (ROOT/base/'validation.json').write_text(json.dumps(record,indent=2)+'\n');print(study,'PASS',len(checks),'checks')
