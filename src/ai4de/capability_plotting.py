"""Six empirical capability panels; no synthetic performance or empty bars."""
import json
import os
from pathlib import Path

os.environ.setdefault('MPLCONFIGDIR', str(Path(__file__).resolve().parents[2]/'.mpl-cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter
import numpy as np

from .analysis import domain_mean
from .artifacts import digest, write_new_json

TITLES = {'A': 'Executed analysis artifacts', 'B': 'Specified-workflow agreement',
          'C': 'Structured reporting fidelity', 'D': 'Effect of specific instructions',
          'E': 'Conformance across studies', 'F': 'Conformance and elapsed time'}
STYLE = {'font.size': 9, 'axes.titlesize': 11, 'axes.labelsize': 9,
         'pdf.fonttype': 42, 'svg.fonttype': 'none', 'axes.spines.top': False,
         'axes.spines.right': False, 'savefig.facecolor': 'white'}


def _metrics(summary, cohort):
    return [r for r in summary['study_metrics'] if r['cohort'] == cohort]


def _has_data(panel, summary, cohort):
    rows = _metrics(summary, cohort)
    endpoint = {'A': 'execution_pass', 'B': 'reference_agreement', 'C': 'reporting_pass',
                'E': 'workflow_conformance', 'F': 'workflow_conformance'}.get(panel)
    if panel == 'D':
        return any(e['cohort'] == cohort and e['endpoint'] == 'reference_agreement' and e['study_points']
                   for e in summary['instruction_effects'])
    return any(r.get(endpoint) is not None and (panel not in 'BE' or r['condition_id'] == 'specific')
               and (panel != 'F' or r['median_elapsed_seconds'] is not None) for r in rows)


def _dot(ax, x, y, color, specific, ci=None, size=6):
    if ci is not None:
        ax.plot(ci, [y, y], color=color, lw=1.5)
    ax.plot(x, y, 's' if specific else 'o', ms=size, markeredgecolor=color,
            markerfacecolor=color if specific else 'white', zorder=4)


def _rates(ax, panel, summary, cohort):
    endpoint = {'A': 'execution_pass', 'B': 'reference_agreement', 'C': 'reporting_pass'}[panel]
    configs = summary['configurations']
    estimates = {(e['config_id'], e['condition_id']): e for e in summary['estimates']
                 if e['cohort'] == cohort and e['endpoint'] == endpoint}
    for y, config in enumerate(configs):
        ax.axhspan(y-.48, y+.48, color='#f5f7fa' if y % 2 == 0 else 'white', zorder=-2)
        for condition in (['specific'] if panel == 'B' else ['ordinary', 'specific']):
            entry = estimates.get((config['id'], condition))
            if entry is None:
                continue
            offset = 0 if panel == 'B' else (-.16 if condition == 'ordinary' else .16)
            points = entry['study_points']
            for j, point in enumerate(sorted(points, key=lambda r: r['study_id'])):
                jitter = (j-(len(points)-1)/2)*.014
                ax.plot(point['value'], y+offset+jitter, '.', color=config['color'], alpha=.32, ms=4)
            if entry['mean'] is not None:
                _dot(ax, entry['mean'], y+offset, config['color'], condition == 'specific', entry['ci'])
    ax.set_yticks(range(len(configs)), [c['label'] for c in configs])
    ax.invert_yaxis(); ax.set_xlim(-.035, 1.035)
    ax.xaxis.set_major_formatter(PercentFormatter(1)); ax.set_xlabel('Fraction of scheduled analyses')
    ax.grid(axis='x', color='#e5e8ed', lw=.7, zorder=-3)


def _effects(ax, summary, cohort):
    configs = summary['configurations']
    effects = {e['config_id']: e for e in summary['instruction_effects']
               if e['cohort'] == cohort and e['endpoint'] == 'reference_agreement'}
    ax.axvline(0, color='#666666', linestyle='--', lw=.8)
    for y, config in enumerate(configs):
        effect = effects.get(config['id'])
        if not effect:
            continue
        for j, point in enumerate(effect['study_points']):
            ax.plot(point['value'], y+(j-(len(effect['study_points'])-1)/2)*.02,
                    '.', color=config['color'], alpha=.35, ms=4)
        if effect['mean_difference'] is not None:
            _dot(ax, effect['mean_difference'], y, config['color'], True, effect['ci'])
    ax.set_yticks(range(len(configs)), [c['label'] for c in configs]); ax.invert_yaxis()
    ax.set_xlim(-1.035, 1.035); ax.set_xlabel('Reference agreement: specific − ordinary')
    ax.xaxis.set_major_formatter(PercentFormatter(1)); ax.grid(axis='x', color='#e5e8ed', lw=.7)


def _heatmap(ax, summary, cohort):
    rows = _metrics(summary, cohort); configs = summary['configurations']
    studies = sorted({(r['domain'], r['study_id']) for r in rows})
    lookup = {(r['study_id'], r['config_id']): r['workflow_conformance'] for r in rows if r['condition_id'] == 'specific'}
    values = np.array([[lookup.get((sid, c['id'])) if lookup.get((sid, c['id'])) is not None else np.nan
                        for c in configs] for _, sid in studies])
    cmap = plt.get_cmap('Blues').with_extremes(bad='#e5e7eb')
    chart = ax.imshow(np.ma.masked_invalid(values), cmap=cmap, vmin=0, vmax=1, aspect='auto')
    ax.set_xticks(range(len(configs)), [c['label'].replace(' · ', '\n') for c in configs], fontsize=8)
    ax.set_yticks(range(len(studies)), [sid for _, sid in studies], fontsize=8)
    for i, (_, sid) in enumerate(studies):
        for j in range(len(configs)):
            v = values[i,j]
            ax.text(j, i, '—' if np.isnan(v) else f'{v:.0%}', ha='center', va='center', fontsize=7,
                    color='white' if not np.isnan(v) and v > .55 else '#31343a')
        if i and studies[i-1][0] != studies[i][0]:
            ax.axhline(i-.5, color='white', lw=2.5)
    bar = ax.figure.colorbar(chart, ax=ax, shrink=.7, pad=.025)
    bar.ax.yaxis.set_major_formatter(PercentFormatter(1)); bar.set_label('Specific-instruction conformance')
    ax.set_xlabel('Grey = unresolved; rows grouped by domain')


def _time(ax, summary, cohort):
    rows = _metrics(summary, cohort)
    for config in summary['configurations']:
        for condition in ('ordinary','specific'):
            items = [r for r in rows if r['config_id'] == config['id'] and r['condition_id'] == condition]
            valid = [r for r in items if r['workflow_conformance'] is not None and r['median_elapsed_seconds'] is not None]
            for row in valid:
                ax.scatter(row['median_elapsed_seconds']/60, row['workflow_conformance'],
                           color=config['color'], s=10, alpha=.2)
            if not valid or len(valid) != len(items):
                continue
            x = domain_mean([{'domain': r['domain'], 'value': r['median_elapsed_seconds']/60} for r in valid])
            y = domain_mean([{'domain': r['domain'], 'value': r['workflow_conformance']} for r in valid])
            _dot(ax, x, y, config['color'], condition == 'specific')
            ax.annotate(config['label'], (x,y), xytext=(5, 5 if condition == 'specific' else -10),
                        textcoords='offset points', fontsize=7, color=config['color'])
    ax.set_ylim(-.04, 1.08); ax.set_xlim(left=0)
    ax.yaxis.set_major_formatter(PercentFormatter(1)); ax.set_ylabel('Computational workflow conformance')
    ax.set_xlabel('Study-median elapsed minutes, equally weighted by domain')
    ax.grid(color='#e5e8ed', lw=.7)


def _draw(ax, panel, summary, cohort):
    ax.set_title(f'{panel}  {TITLES[panel]}', loc='left', fontweight='bold', pad=12)
    if not _has_data(panel, summary, cohort):
        ax.text(.5, .5, 'Awaiting complete study cells', ha='center', va='center', transform=ax.transAxes)
        ax.set_axis_off(); return
    if panel in 'ABC': _rates(ax, panel, summary, cohort)
    elif panel == 'D': _effects(ax, summary, cohort)
    elif panel == 'E': _heatmap(ax, summary, cohort)
    else: _time(ax, summary, cohort)


def _caption(summary, cohort):
    state = 'PARTIAL BATCH · ' if summary['n_missing'] or summary['n_execution_holds'] else ''
    sample = '12-study cohort' if cohort == 'new_studies' and len({r['study_id'] for r in _metrics(summary,cohort)}) == 12 else cohort.replace('_',' ')
    return (state+sample+' · Small dots: study rates; large symbols: equal-domain means; intervals: study bootstrap 95% CI.\n'
            'Structured output and computational conformance only; arbitrary prose and biological validity are not adjudicated.')


def _export(fig, out, name):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    files = []
    for ext in ('pdf','svg','png'):
        path = out/f'{name}.{ext}'; fig.savefig(path, dpi=300, bbox_inches='tight'); files.append(path)
    plt.close(fig)
    return files


def _bind_summary(out, summary, cohort):
    evidence = Path(out)/'figure_provenance.json'
    expected = {'summary_hash': digest(summary), 'cohort': cohort, 'panels': TITLES,
                'n_attempted': summary['n_attempted'], 'n_missing': summary['n_missing']}
    if evidence.exists():
        if json.loads(evidence.read_text()) != expected:
            raise ValueError('Use a fresh figure directory for a changed summary or cohort')
    else:
        write_new_json(evidence, expected)


def _legend(fig, location, **kwargs):
    handles = [Line2D([],[], marker='o', linestyle='', markerfacecolor='white', color='#444444', label='Ordinary request'),
               Line2D([],[], marker='s', linestyle='', color='#444444', label='Specific instructions')]
    fig.legend(handles=handles, loc=location, ncol=2, frameon=False, **kwargs)


def plot_capability_panel(panel, summary, out, cohort='new_studies'):
    if panel not in TITLES:
        raise ValueError('Unknown capability panel')
    if not _has_data(panel, summary, cohort):
        return []
    _bind_summary(out, summary, cohort)
    with plt.rc_context(STYLE):
        fig, ax = plt.subplots(figsize=(7.4, 5.6 if panel == 'E' else 4.7))
        _draw(ax, panel, summary, cohort)
        if panel in 'ACF':
            _legend(fig, 'upper center', bbox_to_anchor=(.54,.93), fontsize=8)
        fig.text(.01, .005, _caption(summary, cohort), fontsize=7, va='bottom')
        fig.tight_layout(rect=(0,.09,1,1))
        return _export(fig, out, 'panel_'+panel)


def plot_capability_overview(summary, out, cohort='new_studies'):
    if not any(_has_data(p, summary, cohort) for p in TITLES):
        return []
    _bind_summary(out, summary, cohort)
    files = [p for panel in TITLES for p in plot_capability_panel(panel, summary, out, cohort)]
    with plt.rc_context(STYLE):
        fig, axes = plt.subplots(3, 2, figsize=(14, 14.2), gridspec_kw={'height_ratios': [1,1,1.2]})
        for panel, ax in zip(TITLES, axes.flat):
            _draw(ax, panel, summary, cohort)
        _legend(fig, 'upper center', bbox_to_anchor=(.5,.978))
        fig.suptitle('Agentic differential-expression analysis', fontsize=17, x=.04, ha='left', y=1)
        fig.text(.04, .01, _caption(summary, cohort), fontsize=8, va='bottom')
        fig.tight_layout(rect=(0,.05,1,.955), h_pad=3, w_pad=3)
        files += _export(fig, out, 'overview')
    return files
