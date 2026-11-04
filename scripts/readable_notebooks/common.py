import textwrap
import nbformat as nbf
from .layout import format_markdown


class Notebook:
    def __init__(self, title):
        self.cells = []
        self.title = title

    def md(self, text, structured=False):
        text = textwrap.dedent(text).strip()
        self.cells.append(nbf.v4.new_markdown_cell(text if structured else format_markdown(text)))

    def code(self, text, visible=False):
        self.cells.append(nbf.v4.new_code_cell(textwrap.dedent(text).strip(),
            metadata={'jupyter': {'source_hidden': not visible}}))

    def figure(self, key, title, design, plot, explanation, evidence='', level=2):
        """Keep the design, plotted output and interpretation in the requested order."""
        self.md('#' * level + ' ' + title + '\n\n' +
                '#' * (level + 1) + ' Experiment design\n\n' + design, structured=True)
        self.cells[-1].metadata['ai4de_figure'] = {'key': key, 'role': 'design'}
        self.code(plot)
        self.cells[-1].metadata['ai4de_figure'] = {'key': key, 'role': 'figure'}
        self.md('#' * (level + 1) + ' How to read this figure\n\n' + explanation, structured=True)
        self.cells[-1].metadata['ai4de_figure'] = {'key': key, 'role': 'explanation'}
        if evidence:
            self.code(evidence)

    def finish(self):
        return nbf.v4.new_notebook(cells=self.cells, metadata={
            'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
            'language_info': {'name': 'python'},
            'ai4de': {'title': self.title, 'model_calls': False, 'saved_evidence_only': True}})


SETUP = r'''
import csv, hashlib, html, json, math
from collections import Counter
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from IPython.display import display, HTML, Image

ROOT = next(p for p in (Path.cwd(), *Path.cwd().parents)
            if (p/'registry/readable-notebooks-evidence-001.json').exists())
read = lambda p: json.loads(Path(p).read_text())
saved = read(ROOT/'registry/readable-notebooks-evidence-001.json')
study_bundle = read(ROOT/'registry/published-reanalysis-notebook-001.json')
papers = {p['study_id']: p for p in study_bundle['studies']}
assessment = read(ROOT/'registry/reliability-assessment-001.json')
runs = assessment['runs']
main_runs = [r for r in runs if r['role'] == 'pilot_new']
repeat_pairs = assessment['repeat_pairs']
assert len(runs) == len({r['episode_id'] for r in runs}) == 780
assert len(main_runs) == 720 and len(papers) == 13
CONFIGS = ['sol-low','sol-medium','sol-xhigh','opus-low','opus-medium','opus-xhigh']
LABELS = {c: ('GPT Sol' if c.startswith('sol') else 'Claude Opus') + ' / ' +
          c.split('-')[1].replace('xhigh','extra high') for c in CONFIGS}
REQUESTS = {'ordinary': 'General request', 'specific': 'Detailed instructions'}
COLORS = {'ordinary': '#C36B32', 'specific': '#246B8E'}
MAIN_STUDIES = sorted({r['study_id'] for r in main_runs})
ALL_STUDIES = MAIN_STUDIES + ['GSE103001']
FIGURES = ROOT/'figures/readable-notebooks'
FIGURES.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({'font.size': 11, 'axes.spines.top': False,
    'axes.spines.right': False, 'figure.facecolor': 'white', 'savefig.facecolor': 'white'})

def value(x):
    if x is None or (isinstance(x,float) and math.isnan(x)): return 'Not available'
    if isinstance(x,float): return f'{x:.6g}'
    if isinstance(x,(dict,list)): return json.dumps(x,ensure_ascii=False)
    return str(x)

def table_html(rows):
    rows=list(rows)
    if not rows: return '<p>No matching records.</p>'
    keys=list(dict.fromkeys(k for r in rows for k in r))
    head='<tr>'+''.join('<th style="padding:6px;text-align:left">'+html.escape(k)+'</th>' for k in keys)+'</tr>'
    body=''.join('<tr>'+''.join('<td style="padding:6px;border-top:1px solid #ddd;vertical-align:top">'+html.escape(value(r.get(k,'')))+'</td>' for k in keys)+'</tr>' for r in rows)
    return '<div style="overflow:auto;max-height:520px"><table>'+head+body+'</table></div>'

def table(rows): display(HTML(table_html(rows)))

def details(title, content, as_table=False):
    if as_table: body=table_html(content)
    else:
        if not isinstance(content,str): content=json.dumps(content,indent=2,ensure_ascii=False)
        body='<pre style="white-space:pre-wrap;max-height:600px;overflow:auto">'+html.escape(content)+'</pre>'
    display(HTML('<details><summary style="cursor:pointer;padding:6px">'+html.escape(title)+'</summary>'+body+'</details>'))

def show_figure(fig, name):
    fig.tight_layout()
    for extension in ('png','svg','pdf'):
        fig.savefig(FIGURES/(name+'.'+extension),dpi=180,bbox_inches='tight')
    display(Image(filename=str(FIGURES/(name+'.png'))))
    plt.close(fig)

def percent(x): return 'Not available' if x is None else f'{100*x:.2f}%'

def estimate(config, condition, endpoint, view='assisted'):
    return next(x for x in saved['summaries'][view]['estimates'] if
        (x['cohort'],x['config_id'],x['condition_id'],x['endpoint']) ==
        ('new_studies',config,condition,endpoint))

def rate_axes(ax, endpoint, title):
    for condition,offset in [('ordinary',-.14),('specific',.14)]:
        for i,config in enumerate(CONFIGS):
            e=estimate(config,condition,endpoint);mean=100*e['mean'];lo,hi=np.array(e['ci'])*100
            ax.scatter([100*s['value'] for s in e['study_points']],
                [i+offset]*len(e['study_points']),s=14,alpha=.2,color=COLORS[condition])
            ax.errorbar(mean,i+offset,xerr=[[max(0,mean-lo)],[max(0,hi-mean)]],
                fmt='o' if condition=='ordinary' else 's',color=COLORS[condition],capsize=2,
                label=REQUESTS[condition] if i==0 else None)
    ax.set(yticks=range(6),yticklabels=[LABELS[c] for c in CONFIGS],xlim=(-3,103),
           xlabel='Analyses passing this check (%)',title=title)
    ax.invert_yaxis()
'''
