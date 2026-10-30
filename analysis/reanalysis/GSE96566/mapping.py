"""Conservative feature matching for the uploaded Table S2, without XLOC joins."""
from collections import defaultdict
from datetime import date, datetime


def restore_declared_infinity(formula, numerator, denominator):
    """Read the exact source '-Inf' token; never evaluate spreadsheet expressions."""
    if formula != '-Inf' or numerator != 0 or not denominator > 0:
        raise ValueError('Unsupported formula or infinite effect inconsistent with group means')
    return float('-inf')


def resolve_query_ids(query, source_rows, fit_rows):
    """Keep shifted source IDs separate from the canonical deposited-ID namespace."""
    query = query.strip()
    if query.startswith('source:'):
        original_id = query.removeprefix('source:')
        return {r['feature_id'] for r in source_rows if r.get('published_id') == original_id}
    rows = list(source_rows) + list(fit_rows)
    if query.startswith(('XLOC_', 'published:')):
        return {r['feature_id'] for r in rows if r.get('feature_id') == query}
    return {r['feature_id'] for r in rows if query in [s.strip() for s in str(r.get('gene','')).split(',')]}


def gene_key(value):
    """Only normalize observed Excel dates and ordering of comma-separated names."""
    if isinstance(value, (date, datetime)):
        return f'{value.day}-{value.strftime("%b")}'
    return ','.join(sorted(part.strip() for part in str(value).strip().split(',')))


def map_rows(published, raw):
    index = defaultdict(list)
    for row in raw:
        index[(gene_key(row['gene']), row['locus'].strip())].append(row)
    result = []
    for row in published:
        candidates = index[(gene_key(row['gene']), row['locus'].strip())]
        match = candidates[0] if len(candidates) == 1 else None
        rule = ('excel_date_and_exact_locus' if isinstance(row['gene'], (date, datetime))
                else 'gene_names_and_exact_locus')
        result.append(dict(published_id=row['gene_id'], published_gene=str(row['gene']),
                           locus=row['locus'].strip(), chromosome=row['locus'].strip().split(':')[0],
                           raw_id=match['gene_id'] if match else None,
                           raw_gene=match['gene'] if match else None,
                           mapping_rule=rule if match else ('ambiguous' if candidates else 'unmapped'),
                           raw_id_candidates=[r['gene_id'] for r in candidates]))
    return result
