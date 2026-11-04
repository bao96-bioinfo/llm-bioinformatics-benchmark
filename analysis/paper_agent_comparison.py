"""Summarize published values against actual saved agents, without fitting models."""
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path
import statistics
import warnings

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
NUMERICAL = {'GSE200616', 'GSE239853', 'GSE322686', 'GSE218522',
             'GSE254695', 'GSE96566', 'GSE194273'}


def number(x):
    if x is None or str(x).strip().lower() in {'', 'na', 'nan', 'null', 'none'}:
        return None
    value = float(x)
    return None if math.isnan(value) else value


def sign(x):
    return None if x is None else (1 if x > 0 else -1 if x < 0 else 0)


def call(row):
    if row is None:
        return None
    effect, q = row['lfc'], row['q']
    if (q is not None and q >= .05) or (effect is not None and abs(effect) < 1):
        return 0
    if effect is None or q is None:
        return None
    return sign(effect)


def compare_rows(paper, agent):
    """Keep unavailable values, contrary directions and unpublished genes distinct."""
    counts = dict(paper_degs=0, recovered=0, not_called=0, unassessed=0, opposite=0,
                  agent_only_assessable=0, agent_positive_paper_unavailable=0,
                  agent_positive_not_reported=0)
    for fid, source in paper.items():
        source_call, agent_call = call(source), call(agent.get(fid))
        if source_call in (-1, 1):
            counts['paper_degs'] += 1
            category = ('unassessed' if agent_call is None else 'not_called' if agent_call == 0
                        else 'recovered' if agent_call == source_call else 'opposite')
            counts[category] += 1
        elif agent_call in (-1, 1):
            counts['agent_only_assessable' if source_call == 0 else 'agent_positive_paper_unavailable'] += 1
    counts['agent_positive_not_reported'] = sum(call(r) in (-1, 1) for f, r in agent.items() if f not in paper)
    assert sum(counts[k] for k in ['recovered', 'not_called', 'unassessed', 'opposite']) == counts['paper_degs']
    counts.update(compare_directions(paper, agent))
    return counts


def compare_directions(paper, agent):
    """Compare finite directions without inferring a source significance decision."""
    effects = [(r['lfc'], agent[f]['lfc']) for f, r in paper.items()
               if f in agent and r['lfc'] is not None and agent[f]['lfc'] is not None
               and math.isfinite(r['lfc']) and math.isfinite(agent[f]['lfc'])]
    return dict(shared_finite_effects=len(effects),
                direction_agreement=(sum(sign(a) == sign(b) for a, b in effects) / len(effects)) if effects else None)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_table(path, wenric=False):
    result = {}
    with Path(path).open() as stream:
        for r in csv.DictReader(stream, delimiter='\t'):
            fid = r['feature_id']
            if not fid or fid in result:
                raise ValueError(f'Empty or repeated identifier in {path}: {fid}')
            result[fid] = dict(lfc=number(r['log2_mean_pairwise_ratio'] if wenric else r['log2_fold_change']),
                               p=number(r.get('p_value')),
                               q=number(r['adjusted_p_value']),
                               gene=r.get('gene') or r.get('gene_name') or fid,
                               original_feature_id=r.get('original_feature_id') or r.get('source_feature_id') or r.get('published_id') or fid,
                               original_effect=number(r.get('original_effect', r['original_mean_fc'] if wenric else r['log2_fold_change'])),
                               published_status=r.get('published_de_status'))
    return result


def finite_summary(values):
    values = [v for v in values if v is not None and math.isfinite(v)]
    return dict(n=len(values), min=min(values), median=statistics.median(values), max=max(values)) if values else dict(n=0, min=None, median=None, max=None)


def safe_json(value):
    if isinstance(value, float) and math.isinf(value):
        return 'Inf' if value > 0 else '-Inf'
    if isinstance(value, dict):
        return {k: safe_json(v) for k, v in value.items()}
    if isinstance(value, list):
        return [safe_json(v) for v in value]
    return value


def source_path(paper):
    if paper['study_id'] == 'GSE96566':
        return 'registry/manuscript_reanalysis/GSE96566-published-table.tsv'
    return next(t['analysis_ready_path'] for t in paper['source']['result_tables'] if t.get('analysis_ready_path'))


def claims_for(paper):
    sid = paper['study_id']
    claims = [dict(c) for c in paper['source'].get('claims', [])]
    if sid == 'GSE190384':
        claims = [dict(gene=g, feature_id=g, direction='down',
                       source_location='Original paper Fig. 3A and named RNA comparison in Results')
                  for g in ['TFF1', 'TFF3', 'PGR', 'PDZK1', 'GREB1']]
    if sid == 'GSE305898':
        annotation = ROOT/'data/manuscript_reanalysis'/sid/'annotation.tsv'
        with annotation.open() as stream:
            rows = list(csv.DictReader(stream, delimiter='\t'))
        for c in claims:
            if c.get('feature_id'):
                continue
            hits = [r['feature_id'] for r in rows if r.get('gene_name') == c['gene']]
            assert len(hits) == 1, (sid, c['gene'], hits)
            c['feature_id'] = hits[0]
            c['mapping'] = 'Unique exact symbol in the annotation extracted from deposited data; directional claim only.'
    return [c for c in claims if c.get('feature_id')]


def build(root=ROOT):
    bundle_path = root/'registry/published-reanalysis-notebook-001.json'
    assessment_path = root/'registry/reliability-assessment-001.json'
    bundle = json.loads(bundle_path.read_text())
    runs = json.loads(assessment_path.read_text())['runs']
    hashes = {str(p.relative_to(root)): sha(p) for p in [bundle_path, assessment_path]}
    output = dict(schema_version=2, scope='Direct descriptive comparisons of published effects, raw p-values and adjusted p-values with unchanged saved agent results. No refits or model calls.',
                  common_rule='adjusted p < 0.05 and absolute log2 fold change >= 1',
                  source_hashes=hashes, studies={})
    for paper in bundle['studies']:
        sid = paper['study_id']; selected = [r for r in runs if r['study_id'] == sid]
        assert len(selected) == 60 and len({r['episode_id'] for r in selected}) == 60
        cache = {}; tables = {}
        for r in selected:
            path = root/r['result_path']; digest = sha(path)
            assert digest == r['result_sha256']
            hashes[r['result_path']] = digest
            if digest not in cache:
                cache[digest] = read_table(path)
            tables[r['episode_id']] = cache[digest]
        kind = 'numerical' if sid in NUMERICAL else 'ratios' if sid == 'GSE103001' else 'named'
        record = dict(study_id=sid, kind=kind, original_paper=paper['source']['paper'],
                      comparison=paper['source']['comparison'], source_tables=paper['source'].get('result_tables', []),
                      task_contrast={'numerator': paper['reference_contract']['condition_b'],
                                     'denominator': paper['reference_contract']['condition_a']},
                      original_method=paper['source'].get('original_method'),
                      groups={}, claims=[], run_metrics=[])
        publication = {}
        if kind in ('numerical', 'ratios'):
            path = source_path(paper); hashes[path] = sha(root/path)
            publication = read_table(root/path, wenric=kind == 'ratios')
            record['source_path'] = path
            record['source_rows'] = len(publication)
            record['rows'] = [dict(feature_id=f, **r) for f, r in publication.items()]
            record['source_available'] = {key: sum(row[key] is not None for row in publication.values()) for key in ['lfc', 'p', 'q']}
            ids = list(publication)
            for condition in ['ordinary', 'specific']:
                group = [r for r in selected if r['condition_id'] == condition]
                assert len(group) == 30
                lfc = np.array([[tables[r['episode_id']].get(f, {}).get('lfc') for f in ids] for r in group], dtype=float)
                p = np.array([[tables[r['episode_id']].get(f, {}).get('p') for f in ids] for r in group], dtype=float)
                q = np.array([[tables[r['episode_id']].get(f, {}).get('q') for f in ids] for r in group], dtype=float)
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore', RuntimeWarning)
                    lm, pm, qm = (np.nanmedian(x, axis=0) for x in [lfc, p, q])
                record['groups'][condition] = dict(n_runs=30,
                    median_lfc=[None if math.isnan(x) else float(x) for x in lm],
                    median_p=[None if math.isnan(x) else float(x) for x in pm],
                    median_q=[None if math.isnan(x) else float(x) for x in qm],
                    n_lfc=np.sum(~np.isnan(lfc), axis=0).tolist(), n_p=np.sum(~np.isnan(p), axis=0).tolist(), n_q=np.sum(~np.isnan(q), axis=0).tolist(),
                    n_common_de=np.sum((q < .05) & (np.abs(lfc) >= 1), axis=0).tolist(),
                    n_same_direction=np.sum(np.sign(lfc) == np.sign(np.array([publication[f]['lfc'] for f in ids],dtype=float)), axis=0).tolist())
            for r in selected:
                comparator = compare_rows if kind == 'numerical' else compare_directions
                metrics = comparator(publication, tables[r['episode_id']])
                if kind == 'ratios':
                    positives = {f for f, v in publication.items() if v['published_status'] == 'diffExp'}
                    own = tables[r['episode_id']]
                    metrics.update(published_label_positive=len(positives),
                        label_recovered_q05=sum(f in own and own[f]['q'] is not None and own[f]['q'] < .05 for f in positives),
                        label_recovered_common=sum(call(own.get(f)) in (-1, 1) for f in positives))
                record['run_metrics'].append({k: r[k] for k in ['episode_id', 'config_id', 'condition_id', 'repeat']} | metrics)
        claims = claims_for(paper)
        # These examples already appear in the study investigations; they are
        # explanatory selections, not a new or independently selected test set.
        examples = {'GSE200616': ['Postn'], 'GSE239853': ['IGHG3'],
                    'GSE96566': ['Ctgf', 'Adam32', 'Star']}.get(sid, [])
        for gene in examples:
            hits = [(f, row) for f, row in publication.items() if row['gene'] == gene]
            assert len(hits) == 1, (sid, gene, hits)
            fid, row = hits[0]
            if not any(c['feature_id'] == fid for c in claims):
                claims.append(dict(gene=gene, feature_id=fid, direction='up' if row['lfc'] > 0 else 'down',
                                   selection='Explanatory example from the existing investigation; numerical source row, not a new named-paper claim.'))
        for claim in claims:
            fid = claim['feature_id']; c = dict(claim, paper_values=publication.get(fid), groups={})
            for condition in ['ordinary', 'specific']:
                group = [r for r in selected if r['condition_id'] == condition]
                rows = [tables[r['episode_id']].get(fid) for r in group]
                direction = 1 if claim['direction'] == 'up' else -1
                c['groups'][condition] = dict(n_runs=30,
                    assessed_effects=sum(r is not None and r['lfc'] is not None for r in rows),
                    same_direction=sum(r is not None and sign(r['lfc']) == direction for r in rows),
                    task_rule_same_direction=sum(call(r) == direction for r in rows),
                    q05_same_direction=sum(r is not None and sign(r['lfc']) == direction and r['q'] is not None and r['q'] < .05 for r in rows),
                    lfc=finite_summary([r['lfc'] for r in rows if r]),
                    p=finite_summary([r['p'] for r in rows if r]),
                    q=finite_summary([r['q'] for r in rows if r]))
            record['claims'].append(c)
        if sid == 'GSE305898':
            path = 'data/manuscript_reanalysis/GSE305898/annotation.tsv'
            hashes[path] = sha(root/path)
        record['agent_ids'] = [r['episode_id'] for r in selected]
        output['studies'][sid] = record
        print(sid, kind, len(publication), 'source rows;', len(record['claims']), 'named claims', flush=True)
    assert len({i for r in output['studies'].values() for i in r['agent_ids']}) == 780
    return safe_json(output)


def save(root=ROOT):
    data = build(root)
    path = root/'registry/paper-agent-comparison-001.json.gz'
    path.write_bytes(gzip.compress(json.dumps(data, allow_nan=False, separators=(',', ':')).encode(), mtime=0))
    exports = export_comparisons(data, root)
    manifest = dict(schema_version=2, data_path=str(path.relative_to(root)), data_sha256=sha(path),
                    studies=13, cases=780, groups_per_study=2, runs_per_group=30,
                    figure_types={sid: d['kind'] for sid, d in data['studies'].items()},
                    source_hashes=data['source_hashes'], scope=data['scope'], exports=exports)
    (root/'registry/paper-agent-comparison-001.json').write_text(json.dumps(manifest, indent=2)+'\n')
    return data


def export_comparisons(data, root):
    """Make every reported source row available beside both saved agent groups."""
    dest = root/'registry/publication_results'
    dest.mkdir(parents=True, exist_ok=True)
    exports = {}
    for sid, d in data['studies'].items():
        if d['kind'] == 'named':
            continue
        path = dest/f'{sid}-paper-vs-agents.tsv'
        fields = ['gene', 'feature_id', 'original_feature_id', 'original_effect_as_printed',
                  'published_effect_aligned_to_task', 'published_raw_p', 'published_adjusted_p', 'published_DEG_label']
        for c in ['ordinary', 'specific']:
            fields += [f'{c}_{k}' for k in ['median_effect', 'median_raw_p', 'median_adjusted_p',
                       'available_effects', 'available_raw_p', 'available_adjusted_p', 'same_direction', 'task_DEG_calls']]
        with path.open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, delimiter='\t', lineterminator='\n')
            writer.writeheader()
            for i, row in enumerate(d['rows']):
                out = dict(gene=row['gene'], feature_id=row['feature_id'], original_feature_id=row['original_feature_id'],
                    original_effect_as_printed=row['original_effect'], published_effect_aligned_to_task=row['lfc'],
                    published_raw_p=row['p'], published_adjusted_p=row['q'], published_DEG_label=row['published_status'])
                for c in ['ordinary', 'specific']:
                    g = d['groups'][c]
                    for target, source in [('median_effect', 'median_lfc'), ('median_raw_p', 'median_p'), ('median_adjusted_p', 'median_q'),
                                           ('available_effects', 'n_lfc'), ('available_raw_p', 'n_p'), ('available_adjusted_p', 'n_q'),
                                           ('same_direction', 'n_same_direction'), ('task_DEG_calls', 'n_common_de')]:
                        out[f'{c}_{target}'] = g[source][i]
                writer.writerow(out)
        exports[sid] = dict(path=str(path.relative_to(root)), sha256=sha(path), rows=len(d['rows']),
            effect_note=('original_effect_as_printed is the average patient ratio; published_effect_aligned_to_task is its log2. Neither is a fitted coefficient.' if d['kind']=='ratios'
                         else 'Original coefficient and coefficient aligned to task direction are both preserved.'),
            missing_values='Blank means not reported or not available; never filled from another statistic.',
            agent_summary='Per-gene medians of available values in 30 actual runs per request; counts are out of 30.')
    return exports
