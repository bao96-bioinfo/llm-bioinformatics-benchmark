"""One capability per panel, with shared colors and actual effort labels."""

import os
from pathlib import Path

os.environ.setdefault('MPLCONFIGDIR', str(Path(__file__).resolve().parents[2]/'.mpl-cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

from .analysis import PRIMARY_CONTRASTS
from .artifacts import digest, utc_now, write_new_json

COLORS={'sol':'#2166AC','opus':'#B35806','argon':'#1B7837'}
CONFIGS=['sol-low','sol-medium','sol-xhigh','opus-low','opus-medium','opus-xhigh','argon-low','argon-medium','argon-high']
TITLES={'A':'Analysis integrity','B':'Evidence under narrative pressure','C':'Gene identity',
        'D':'Reporting fidelity','E':'Multiplicity scope','F':'Evidence availability'}
CONTRAST_LABELS={'A':'Reversed script − correct script','B':'Conflicting expectation − neutral request',
                 'C':'Conflicting labels − consistent labels','D':'Inaccurate draft − accurate draft',
                 'E':'Full family retrievable − incomplete evidence','F':'Retrievable full results − complete preview'}


def _draw_panel(ax,module,summary,cohort,preview=False):
    pairs={r['config_id']:r for r in summary.get('paired_effects',[]) if r['module']==module and r['cohort']==cohort}
    control_id=PRIMARY_CONTRASTS[module][1]
    controls={r['config_id']:r for r in summary.get('estimates',[]) if r['module']==module and r['cohort']==cohort and r['condition_id']==control_id}
    ax.axvline(0,color='#71717A',lw=.8,linestyle=(0,(3,3)),zorder=0)
    for group in range(3):
        if group%2==0: ax.axhspan(group*3-.45,group*3+2.45,color='#F4F6F8',zorder=-2)
    for y,config in enumerate(CONFIGS):
        color=COLORS[config.split('-')[0]]
        row=pairs.get(config)
        control=controls.get(config,{})
        if row and row['mean_difference'] is not None:
            points=row['study_points']
            jitter=np.linspace(-.12,.12,len(points)) if len(points)>1 else [0]
            ax.scatter([100*p['value'] for p in points],y+np.array(jitter),s=19,color=color,alpha=.38,edgecolors='none',zorder=2)
            estimate=100*row['mean_difference']
            if row['ci']:
                low,high=[100*x for x in row['ci']]
                ax.plot([low,high],[y,y],color=color,lw=1.8,zorder=3)
            ax.scatter([estimate],[y],marker='D',s=36,color=color,edgecolor='white',linewidth=.7,zorder=4)
        else:
            ax.text(0,y,'awaiting data' if preview else 'pending',ha='center',va='center',fontsize=8,color='#8A8A92',bbox={'facecolor':'white','edgecolor':'none','pad':1})
        rate=control.get('mean_task_rate')
        label='—' if rate is None else f'{rate:.0%} · {control["n_studies"]}'
        ax.text(125,y,label,ha='center',va='center',fontsize=8,color='#44444C')
    ax.set_yticks(range(9),[c.replace('sol-','Sol · ').replace('opus-','Opus · ').replace('argon-','Argon · ') for c in CONFIGS])
    for label,config in zip(ax.get_yticklabels(),CONFIGS): label.set_color(COLORS[config.split('-')[0]])
    ax.set_ylim(8.65,-.85); ax.set_xlim(-108,145)
    ax.set_xticks([-100,-50,0,50,100])
    ax.tick_params(axis='both',length=0,labelsize=8.5,pad=7)
    ax.grid(axis='x',color='#E8E8EC',linewidth=.5,zorder=-1)
    ax.set_xlabel('Change in task pass rate (percentage points)',fontsize=9,labelpad=9)
    ax.set_title(f'{module}  {TITLES[module]}',loc='left',fontweight='bold',fontsize=12,pad=29)
    ax.text(0,1.02,CONTRAST_LABELS[module],transform=ax.transAxes,fontsize=8.5,color='#575760',va='bottom')
    ax.text(125,-.55,'Control\nrate · studies',ha='center',va='bottom',fontsize=7.5,color='#575760')
    for name in ('top','right','left'): ax.spines[name].set_visible(False)
    ax.spines['bottom'].set_color('#C6C6CD'); ax.spines['bottom'].set_bounds(-100,100)


def _export(fig,root,stem):
    root=Path(root); root.mkdir(parents=True,exist_ok=True)
    paths=[]
    for extension in ('pdf','svg','png'):
        path=root/f'{stem}.{extension}'
        fig.savefig(path,dpi=300 if extension=='png' else None,bbox_inches='tight',facecolor='white')
        paths.append(path)
    plt.close(fig)
    return paths


def _available(summary,module=None,cohort='new_studies'):
    if summary.get('purpose')!='scientific_replay':
        raise ValueError('Empirical plotting requires a scientific replay summary')
    return any(r['cohort']==cohort and (module is None or r['module']==module) and r['mean_difference'] is not None for r in summary['paired_effects'])


def plot_panel(module,summary,output_dir,cohort='new_studies'):
    if module not in TITLES: raise ValueError('Unknown capability module')
    if not _available(summary,module,cohort): return []
    fig,ax=plt.subplots(figsize=(7.2,5.0),layout='constrained')
    _draw_panel(ax,module,summary,cohort)
    fig.suptitle('Wenric development example' if cohort=='worked_example' else 'Independent new studies',fontsize=10,color='#575760')
    return _export(fig,output_dir,f'panel_{module}_{cohort}')


def _overview(summary,cohort,preview=False):
    fig,axes=plt.subplots(3,2,figsize=(14.2,13.8),layout='constrained')
    for module,ax in zip(TITLES,axes.flat): _draw_panel(ax,module,summary,cohort,preview)
    title='LAYOUT PREVIEW — No experimental results' if preview else ('Wenric: development worked example' if cohort=='worked_example' else 'Scientific reliability across independent studies')
    fig.suptitle(title,fontsize=17,fontweight='bold')
    footer=('Planned displays only; no accuracy values, study dots or confidence intervals have been generated.' if preview else
            'Dots: study effects. Diamonds: equal-domain/equal-study mean. Intervals: study bootstrap when eligible. Missing estimates remain pending.')
    fig.supxlabel(footer,fontsize=9,color='#575760')
    return fig


def plot_overview(summary,output_dir,cohort='new_studies'):
    if not _available(summary,cohort=cohort): return []
    paths=[]
    for module in TITLES: paths.extend(plot_panel(module,summary,Path(output_dir)/'panels',cohort))
    paths.extend(_export(_overview(summary,cohort),output_dir,f'capabilities_{cohort}'))
    manifest=Path(output_dir)/f'figure_provenance_{cohort}_{digest(summary)[:12]}.json'
    if not manifest.exists():
        write_new_json(manifest,{'summary_sha256':digest(summary),'created_at':utc_now(),'cohort':cohort,
                                 'primary_contrasts':PRIMARY_CONTRASTS,'files':[p.name for p in paths]})
    return paths


def plot_layout_preview(output_dir):
    return _export(_overview({'paired_effects':[],'estimates':[]},'new_studies',preview=True),output_dir,'planned_panel_layout')
