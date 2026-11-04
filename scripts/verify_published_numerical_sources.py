#!/usr/bin/env python3
"""Compare every extracted effect/p/q with the original workbook or PDF, read only.

Requires openpyxl and pypdf. Does not fit models or overwrite source extracts.
"""
import csv
import datetime
import hashlib
import json
import math
from pathlib import Path
import re

import openpyxl
from openpyxl.utils.datetime import to_excel
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
NUMERICAL = {'GSE200616', 'GSE239853', 'GSE322686', 'GSE218522',
             'GSE254695', 'GSE96566', 'GSE194273'}


def number(value):
    if value is None or str(value).strip().lower() in {'', 'na', 'nan', 'null'}:
        return None
    return float(str(value).removeprefix('='))


def same(a, b):
    if a is None or b is None:
        return a is b
    return a == b or math.isclose(a, b, rel_tol=2e-14, abs_tol=0)


def pdf_values(path):
    pdf = PdfReader(path)
    output = {}
    for section, identity_pages, value_pages, expected in [
        ('1a', range(8, 29), range(29, 50), 723),
        ('1b', range(51, 64), range(64, 77), 447),
    ]:
        identities, values = {}, {}
        for page in identity_pages:
            for line in pdf.pages[page - 1].extract_text().splitlines():
                match = re.match(r'^\s*(\d+)\s+(ENSG\d+)\s+(\S+)', line)
                if match:
                    order = int(match[1]); assert order not in identities
                    identities[order] = match[2]
        for page in value_pages:
            for line in pdf.pages[page - 1].extract_text().splitlines():
                fields = line.split()
                if len(fields) == 10 and fields[0].isdigit() and fields[2].isdigit() and fields[3].isdigit():
                    order = int(fields[0]); assert order not in values
                    values[order] = [number(fields[i]) for i in (5, 8, 9)]
        assert set(identities) == set(values) == set(range(1, expected + 1))
        for order, fid in identities.items():
            assert fid not in output
            output[fid] = values[order]
    return output


def verify():
    bundle = json.loads((ROOT/'registry/published-reanalysis-notebook-001.json').read_text())
    report = dict(checked_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  scope='Every existing numerical extraction compared with original source cells or PDF rows; no refits.', studies={})
    for paper in bundle['studies']:
        sid = paper['study_id']
        if sid not in NUMERICAL:
            continue
        spec = next(t for t in paper['source']['result_tables'] if t.get('analysis_ready_path'))
        original = ROOT/spec['local_path']
        canonical = ROOT/('registry/manuscript_reanalysis/GSE96566-published-table.tsv' if sid == 'GSE96566' else spec['analysis_ready_path'])
        with canonical.open() as stream:
            rows = list(csv.DictReader(stream, delimiter='\t'))
        if original.suffix == '.pdf':
            values = pdf_values(original)
            assert len(values) == len(rows)
            source_rows = [values[r['feature_id']] for r in rows]
        else:
            book = openpyxl.load_workbook(original, read_only=True, data_only=False)
            sheet = book[spec.get('sheet') or spec['sheet_or_section']]
            raw = list(sheet.iter_rows(values_only=True))
            columns, start = {
                'GSE200616': ((21, 18, 19), 2), 'GSE239853': ((1, 3, 4), 4),
                'GSE322686': ((11, 14, 15), 3), 'GSE218522': ((23, 27, 28), 3),
                'GSE96566': ((10, None, 11), 5), 'GSE194273': ((2, 5, 6), 2),
            }[sid]
            assert len(raw) - start + 1 == len(rows), (sid, len(raw), len(rows))
            source_rows = []
            for index, row in enumerate(rows, start):
                source = raw[index - 1]
                fid = source[0]
                if isinstance(fid, (datetime.datetime, datetime.date)):
                    fid = str(int(to_excel(fid)))  # preserve the literal damaged Excel serial
                expected_id = row.get('original_feature_id') or row.get('source_feature_id') or row.get('published_id') or row['feature_id']
                assert str(fid) == expected_id, (sid, index, fid, expected_id)
                source_rows.append([number(source[col]) if col is not None else None for col in columns])
        multiplier = spec.get('effect_multiplier', 1)
        for row, source in zip(rows, source_rows):
            for i, field in enumerate(['log2_fold_change', 'p_value', 'adjusted_p_value']):
                value = source[i]
                if i == 0 and value is not None:
                    value *= multiplier
                assert same(value, number(row[field])), (sid, row['feature_id'], field, value, row[field])
        record = dict(study_id=sid, source_url=spec['source_url'], original_path=spec['local_path'],
                      original_sha256=hashlib.sha256(original.read_bytes()).hexdigest(),
                      extraction_path=str(canonical.relative_to(ROOT)),
                      extraction_sha256=hashlib.sha256(canonical.read_bytes()).hexdigest(),
                      rows=len(rows), verified_fields=['log2_fold_change', 'p_value', 'adjusted_p_value'],
                      available={key: sum(number(r[key]) is not None for r in rows) for key in ['log2_fold_change', 'p_value', 'adjusted_p_value']},
                      effect_multiplier=multiplier, original_columns={k: spec.get(k) for k in ['effect_column', 'p_column', 'q_column']},
                      numerical_mismatches=0, sheet_or_section=spec.get('sheet') or spec.get('sheet_or_section'))
        report['studies'][sid] = record
        print(sid, record['rows'], record['available'], 'all source values verified', flush=True)
    assert len(report['studies']) == 7
    path = ROOT/'registry/publication-source-verification-001.json'
    path.write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    verify()
