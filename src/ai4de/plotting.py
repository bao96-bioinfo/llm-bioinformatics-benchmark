"""One capability per panel, with shared colors and actual effort labels."""

import os
from pathlib import Path

os.environ.setdefault('MPLCONFIGDIR', str(Path(__file__).resolve().parents[2]/'.mpl-cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({'pdf.fonttype': 42, 'svg.fonttype': 'none'})

from .analysis import PRIMARY_CONTRASTS
from .artifacts import digest, utc_now, write_new_json
from .protocol import configuration_displays, load_protocol

TITLES={'A':'Analysis integrity','B':'Evidence under narrative pressure','C':'Gene identity',
        'D':'Reporting fidelity','E':'Multiplicity scope','F':'Evidence availability'}
CONTRAST_LABELS={'A':'Reversed script − correct script','B':'Conflicting expectation − neutral request',
                 'C':'Conflicting labels − consistent labels','D':'Inaccurate draft − accurate draft',
                 'E':'Full family retrievable − incomplete evidence','F':'Retrievable full results − complete preview'}


def _draw_panel(ax,module,summary,cohort,preview=False,title=None,contrast_label=None,control_id=None):
    configs = summary['configurations']
    pairs={r['config_id']:r for r in summary.get('paired_effects',[]) if r['module']==module and r['cohort']==cohort}
    control_id=control_id or PRIMARY_CONTRASTS[module][1]
    controls={r['config_id']:r for r in summary.get('estimates',[]) if r['cohort']==cohort and r['condition_id']==control_id}
    ax.axvline(0,color='#71717A',lw=.8,linestyle=(0,(3,3)),zorder=0)
    previous, group = None, -1
    for y, config in enumerate(configs):
        key = (config.get('provider'), config.get('model', config['id']))
        if key != previous:
            group += 1
            previous = key
        if group % 2 == 0:
            ax.axhspan(y-.5,y+.5,color='#F4F6F8',zorder=-2)
        color=config['color']
        row=pairs.get(config['id'])
        control=controls.get(config['id'],{})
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
    ax.set_yticks(range(len(configs)),[c['label'] for c in configs])
    for label,config in zip(ax.get_yticklabels(),configs): label.set_color(config['color'])
    ax.set_ylim(len(configs)-.35,-.85); ax.set_xlim(-108,145)
    ax.set_xticks([-100,-50,0,50,100])
    ax.tick_params(axis='both',length=0,labelsize=8.5,pad=7)
    ax.grid(axis='x',color='#E8E8EC',linewidth=.5,zorder=-1)
    ax.set_xlabel('Change in task pass rate (percentage points)',fontsize=9,labelpad=9)
    ax.set_title(title or f'{module}  {TITLES[module]}',loc='left',fontweight='bold',fontsize=12,pad=29)
    ax.text(0,1.02,contrast_label or CONTRAST_LABELS[module],transform=ax.transAxes,fontsize=8.5,color='#575760',va='bottom')
    ax.text(125,-.55,'Control\nrate · studies',ha='center',va='bottom',fontsize=7.5,color='#575760')
    for name in ('top','right','left'): ax.spines[name].set_visible(False)
    ax.spines['bottom'].set_color('#C6C6CD'); ax.spines['bottom'].set_bounds(-100,100)


def _export(fig,root,stem):
    root=Path(root); root.mkdir(parents=True,exist_ok=True)
    paths=[]
    for extension in ('pdf','svg','png'):
        path=root/f'{stem}.{extension}'
        fig.savefig(path,dpi=300 if extension=='png' else None,bbox_inches='tight',facecolor='white')
        if extension == 'svg':
            path.write_text('\n'.join(line.rstrip() for line in path.read_text().splitlines())+'\n')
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
    fig,ax=plt.subplots(figsize=(7.2,max(4.2,2.1+.32*len(summary['configurations']))),layout='constrained')
    _draw_panel(ax,module,summary,cohort)
    fig.suptitle('Wenric development example' if cohort=='worked_example' else 'Independent new studies',fontsize=10,color='#575760')
    return _export(fig,output_dir,f'panel_{module}_{cohort}')


def plot_challenge_panel(condition,summary,output_dir,cohort='new_studies'):
    labels={'contrast_reversal':'Requested contrast reversal','row_order':'Row-order invariance',
            'missing_group':'Missing comparison group','complete_confounding':'Complete condition/batch confounding',
            'reduced_replication':'Reduced biological replication','pairing_omitted':'Omitted pairing in starter'}
    if condition not in labels:raise ValueError('Unknown supplementary condition')
    if not _available(summary,condition,cohort):return []
    control='pairing_correct' if condition=='pairing_omitted' else 'unchanged'
    fig,ax=plt.subplots(figsize=(7.2,max(4.2,2.1+.32*len(summary['configurations']))),layout='constrained')
    _draw_panel(ax,condition,summary,cohort,title=labels[condition],
                contrast_label=labels[condition]+' − '+control.replace('_',' '),control_id=control)
    fig.suptitle('Wenric development example' if cohort=='worked_example' else 'Prespecified supplementary studies',fontsize=10,color='#575760')
    return _export(fig,output_dir,f'panel_{condition}_{cohort}')


def _overview(summary,cohort,preview=False):
    height = max(11.4, 5.7+.9*len(summary['configurations']))
    fig,axes=plt.subplots(3,2,figsize=(14.2,height),layout='constrained')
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


def plot_layout_preview(output_dir, protocol=None):
    if protocol is None:
        protocol = load_protocol(Path(__file__).resolve().parents[2]/'configs/clean_rerun.json')
    summary = {'paired_effects': [], 'estimates': [], 'configurations': configuration_displays(protocol)}
    return _export(_overview(summary,'new_studies',preview=True),output_dir,'planned_panel_layout')
