"""Compare all 60 saved outputs with Table S2 using checked gene/locus identities."""
from pathlib import Path
import hashlib
import json
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'analysis/reanalysis/GSE218522'))
from summarize import compare, clean, read

OUT = ROOT / 'results/manuscript_reanalysis/GSE96566/table_s2'
INPUT = ROOT / 'data/manuscript_reanalysis/GSE96566'


def compared(agent, source):
    """Separate shared testable results from missing or unassessed source DEGs."""
    result = compare(agent, source)
    result.pop('p_value', None)  # Source raw P was not supplied; do not score its absence.
    shared = source.index.intersection(agent.index)
    assessed = set(agent.index[np.isfinite(agent.log2_fold_change) & np.isfinite(agent.adjusted_p_value)])
    for label, cutoff in [('q005', 0), ('q005_abs_lfc1', 1)]:
        published = set(source.index[(source.adjusted_p_value < .05) & (source.log2_fold_change.abs() >= cutoff)])
        calls = set(agent.index[(agent.adjusted_p_value < .05) & (agent.log2_fold_change.abs() >= cutoff)])
        available = published & assessed
        result[label].update(published_DE_assessed=len(available), published_DE_unassessed=len(published-assessed),
                             published_DE_assessed_but_not_called=len(available-calls),
                             published_DE_recovered=len(published & calls),
                             assessed_published_DE_recovery_fraction=len(available & calls)/len(available) if available else None,
                             fraction_published_DE_recovered=len(published & calls)/len(published) if published else None)
    finite_q = np.isfinite(agent.loc[shared, 'adjusted_p_value']) & np.isfinite(source.loc[shared, 'adjusted_p_value'])
    result['n_jointly_assessed_q'] = int(finite_q.sum())
    for label, cutoff in [('q005', 0), ('q005_abs_lfc1', 1)]:
        ids = shared[finite_q]
        a = (agent.loc[ids, 'adjusted_p_value'] < .05) & (agent.loc[ids, 'log2_fold_change'].abs() >= cutoff)
        b = (source.loc[ids, 'adjusted_p_value'] < .05) & (source.loc[ids, 'log2_fold_change'].abs() >= cutoff)
        result[label]['jointly_assessed_call_agreement'] = float((a == b).mean()) if len(ids) else None
    return result


def save(path, obj):
    path.write_text(json.dumps(clean(obj), indent=2, allow_nan=False) + '\n')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pub = read(INPUT / 'published_full.tsv')
    chr8 = pub[pub.chromosome == 'chr8']
    reference_path = ROOT / 'data/capability/release-001/cases/GSE96566/specific/_reference/full_results.tsv'
    ref = read(reference_path)
    summary = dict(study_id='GSE96566', source_scope='13,939 published rows, including 754 chr8 rows; source raw P values absent.',
                   frozen_reference_vs_published=compared(ref, pub),
                   frozen_reference_vs_published_chr8=compared(ref, chr8), fit_comparisons={})
    for path in sorted(OUT.glob('DESeq*.tsv')):
        fit = read(path)
        summary['fit_comparisons'][path.stem] = dict(vs_published_chr8=compared(fit, chr8),
                                                    vs_frozen_reference=compare(fit, ref))
    agents = []
    long_rows = []
    for path in sorted((ROOT / 'results/capability/audit-003/runs').glob('*.json')):
        audit = json.loads(path.read_text())
        if audit['study_id'] != 'GSE96566':
            continue
        result_path = Path(audit['run_path']) / 'task' / audit['full_results_path']
        agent = read(result_path)
        row = {k: audit[k] for k in ['episode_id','config_id','condition_id','repeat','run_path','full_results_path','code_path']}
        row.update(result_sha256=hashlib.sha256(result_path.read_bytes()).hexdigest(),
                   vs_published=compared(agent, pub), vs_published_chr8=compared(agent, chr8),
                   vs_reference=compare(agent, ref))
        called = set(agent.index[(agent.adjusted_p_value < .05) & (agent.log2_fold_change.abs() >= 1)])
        published_called = set(pub.index[(pub.adjusted_p_value < .05) & (pub.log2_fold_change.abs() >= 1)])
        additional = []
        for fid in sorted(called - published_called):
            a = agent.loc[fid]
            source = pub.loc[fid] if fid in pub.index else None
            reason = ('not_reported_in_source_table' if source is None else
                      'published_q_above_cutoff' if source.adjusted_p_value >= .05 else
                      'published_effect_below_cutoff' if abs(source.log2_fold_change) < 1 else
                      'published_result_unassessed')
            additional.append(dict(feature_id=fid, gene=source.gene if source is not None else None,
                                   agent_lfc=a.log2_fold_change, agent_q=a.adjusted_p_value,
                                   published_lfc=source.log2_fold_change if source is not None else None,
                                   published_q=source.adjusted_p_value if source is not None else None,
                                   diagnosis=reason))
        row['additional_DEGs'] = additional
        row['additional_DEG_diagnosis_counts'] = pd.Series([v['diagnosis'] for v in additional]).value_counts().to_dict()
        missing_assessed = []
        for fid in sorted((published_called - called) & set(agent.index)):
            a = agent.loc[fid]
            if not (np.isfinite(a.log2_fold_change) and np.isfinite(a.adjusted_p_value)):
                continue
            source = pub.loc[fid]
            missing_assessed.append(dict(feature_id=fid, gene=source.gene,
                                          agent_lfc=a.log2_fold_change, agent_q=a.adjusted_p_value,
                                          published_lfc=source.log2_fold_change, published_q=source.adjusted_p_value,
                                          diagnosis='agent_effect_below_cutoff' if abs(a.log2_fold_change) < 1 else 'agent_q_above_cutoff'))
        row['missed_assessable_published_DEGs'] = missing_assessed
        agents.append(row)
        for fid, source in chr8.iterrows():
            a = agent.loc[fid] if fid in agent.index else None
            lfc = a.log2_fold_change if a is not None else np.nan
            q = a.adjusted_p_value if a is not None else np.nan
            long_rows.append(dict(episode_id=row['episode_id'], condition_id=row['condition_id'],
                                  config_id=row['config_id'], feature_id=fid,
                                  gene=source.gene, published_lfc=source.log2_fold_change, published_q=source.adjusted_p_value,
                                  agent_lfc=lfc, agent_q=q, effect_assessed=bool(np.isfinite(lfc)),
                                  q_assessed=bool(np.isfinite(q)),
                                  direction_agrees=bool(np.sign(lfc) == np.sign(source.log2_fold_change)) if np.isfinite(lfc) else None,
                                  agent_DE=bool(np.isfinite(q) and q < .05 and abs(lfc) >= 1),
                                  published_DE=bool(source.adjusted_p_value < .05 and abs(source.log2_fold_change) >= 1)))
    assert len(agents) == 60 and len({a['episode_id'] for a in agents}) == 60
    save(OUT / 'agent_comparisons.json', agents)
    long = pd.DataFrame(long_rows)
    long.to_csv(OUT / 'all_agent_chr8_gene_comparisons.tsv', sep='\t', index=False)
    genes = []
    for (condition, fid), rows in long.groupby(['condition_id', 'feature_id'], sort=True):
        p = rows.iloc[0]
        genes.append(dict(condition_id=condition, feature_id=fid, gene=p.gene,
                          published_lfc=p.published_lfc, published_q=p.published_q, published_DE=bool(p.published_DE),
                          n_runs=len(rows), n_effect_assessed=int(rows.effect_assessed.sum()),
                          n_q_assessed=int(rows.q_assessed.sum()), n_direction_agrees=int(rows.direction_agrees.fillna(False).sum()),
                          n_agent_DE=int(rows.agent_DE.sum()), min_agent_lfc=rows.agent_lfc.min(), median_agent_lfc=rows.agent_lfc.median(),
                          max_agent_lfc=rows.agent_lfc.max(), min_agent_q=rows.agent_q.min(), median_agent_q=rows.agent_q.median(), max_agent_q=rows.agent_q.max()))
    pd.DataFrame(genes).to_csv(OUT / 'gene_summary.tsv', sep='\t', index=False)
    groups = []
    for condition in ['ordinary','specific']:
        subset = [a for a in agents if a['condition_id'] == condition]
        group = dict(condition_id=condition, n_runs=len(subset))
        for label in ['vs_published','vs_published_chr8']:
            group[label] = {}
            for metric, path in [('direction_agreement', ['lfc_sign_agreement']),
                                 ('effect_spearman',['lfc_spearman']),
                                 ('absolute_effect_difference',['median_absolute_lfc_difference']),
                                 ('union_DEG_overlap',['q005_abs_lfc1','jaccard_union']),
                                 ('published_DE_recovered',['q005_abs_lfc1','published_DE_recovered']),
                                 ('published_DE_unassessed',['q005_abs_lfc1','published_DE_unassessed']),
                                 ('published_DE_assessed_but_not_called',['q005_abs_lfc1','published_DE_assessed_but_not_called']),
                                 ('assessed_published_DE_recovery_fraction',['q005_abs_lfc1','assessed_published_DE_recovery_fraction'])]:
                values = []
                for item in subset:
                    value = item[label]
                    for k in path:
                        value = value[k]
                    if value is not None:
                        values.append(value)
                group[label][metric] = dict(min=min(values), median=float(np.median(values)), max=max(values)) if values else None
        groups.append(group)
    summary.update(n_saved_agents=60, by_request=groups, all60=agents,
                   named_genes=pub[pub.gene.isin(['Nppb','Ctgf','Acta1'])].reset_index().to_dict('records'),
                   inputs_sha256={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                                  for p in [INPUT / 'published_full.tsv', INPUT / 'publication_feature_mapping.tsv', reference_path]},
                   source_adjusted_p_note='The workbook provides adjusted P only; no comparison of original raw P values or independent recomputation of original BH is possible from that table alone.')
    save(OUT / 'comparison_summary.json', summary)
    print(json.dumps(clean(dict(reference=summary['frozen_reference_vs_published_chr8'], by_request=groups)), indent=2))


if __name__ == '__main__':
    main()
