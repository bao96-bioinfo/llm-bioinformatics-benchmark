"""Self-contained notebook plotting code for direct publication comparisons."""

HELPERS = r'''
import gzip
comparison_manifest=read(ROOT/'registry/paper-agent-comparison-001.json')
comparison_path=ROOT/comparison_manifest['data_path']
assert hashlib.sha256(comparison_path.read_bytes()).hexdigest()==comparison_manifest['data_sha256']
direct_comparisons=json.loads(gzip.decompress(comparison_path.read_bytes()))['studies']
assert len(direct_comparisons)==13
assert len({i for p in direct_comparisons.values() for i in p['agent_ids']})==780

def direct_array(values):
    return np.array([float(v) if v is not None else np.nan for v in values])

def direct_figure(sid):
    d=direct_comparisons[sid]
    if d['kind']=='numerical':
        fig=plt.figure(figsize=(15,8.3));grid=fig.add_gridspec(2,3,height_ratios=[1,.7],hspace=.55)
        axes=[fig.add_subplot(grid[0,j]) for j in range(3)]
        values=[(direct_array([r['lfc'] for r in d['rows']]),direct_array([r['q'] for r in d['rows']]))]
        values += [(direct_array(d['groups'][c]['median_lfc']),direct_array(d['groups'][c]['median_q'])) for c in ['ordinary','specific']]
        finite_effects=np.concatenate([x[np.isfinite(x)] for x,q in values])
        xmax=max(1.5,float(np.max(np.abs(finite_effects)))*1.05)
        ymax=min(50,max(2,float(max(np.max(-np.log10(np.maximum(q[np.isfinite(q)&np.isfinite(x)],1e-300))) for x,q in values))))*1.05
        for ax,(x,q),title in zip(axes,values,['A. Original publication','B. Agents: general request','C. Agents: detailed instructions']):
            good=np.isfinite(x)&np.isfinite(q)
            y=-np.log10(np.maximum(q[good],1e-300));xx=x[good]
            positive=(q[good]<.05)&(np.abs(xx)>=1)
            colors=np.where(positive,np.where(xx>0,'#368467','#8C65A8'),'#BAC2C7')
            ax.scatter(xx,np.minimum(y,50),c=colors,s=6,alpha=.5,linewidths=0,rasterized=True)
            ax.axhline(-np.log10(.05),color='#717D86',ls='--',lw=.8)
            for edge in [-1,1]:ax.axvline(edge,color='#717D86',ls=':',lw=.8)
            ax.set(title=title,xlabel='Log2 fold change',ylabel='−log10 adjusted p-value',xlim=(-xmax,xmax),ylim=(-ymax*.01,ymax))
            ax.text(.03,.97,f'{int(good.sum()):,} genes plotted',transform=ax.transAxes,va='top',fontsize=9)
            if ax is not axes[0]:
                condition='ordinary' if ax is axes[1] else 'specific'
                g=d['groups'][condition]
                available=np.concatenate([np.array(g['n_lfc'])[good],np.array(g['n_q'])[good]])
                ax.text(.03,.91,f'Medians; {int(available.min())}–{int(available.max())} runs/value',transform=ax.transAxes,va='top',fontsize=8)
        ax=fig.add_subplot(grid[1,:]);labels=['Recovered, same direction','Not called a DEG','Unassessed','Opposite DEG direction']
        keys=['recovered','not_called','unassessed','opposite'];colors=['#368467','#DDA252','#BEC5CB','#A44C52']
        total=d['run_metrics'][0]['paper_degs']
        for j,c in enumerate(['ordinary','specific']):
            rows=[r for r in d['run_metrics'] if r['condition_id']==c];left=0
            for key,label,color in zip(keys,labels,colors):
                count=float(np.mean([r[key] for r in rows]));ax.barh(j,count,left=left,color=color,label=label if j==0 else None,height=.48)
                if count>max(1,total*.025):ax.text(left+count/2,j,f'{count:,.1f}'.rstrip('0').rstrip('.'),ha='center',va='center',fontsize=10)
                left+=count
        ax.set(title=f'D. Recovery of {total:,} DEGs in the published table under the common rule',
               yticks=[0,1],yticklabels=['General request','Detailed instructions'],xlabel='Mean number of genes per actual analysis (30 analyses per request)',xlim=(0,max(1,total)*1.015))
        ax.invert_yaxis();ax.legend(ncol=4,frameon=False,loc='upper center',bbox_to_anchor=(.5,-.35),fontsize=10)
        fig.subplots_adjust(bottom=.17,left=.09,right=.98,top=.94)
    elif d['kind']=='named':
        claims=d['claims'];n=len(claims);fig,(left,right)=plt.subplots(1,2,figsize=(14,max(4.7,.62*n+2.5)),gridspec_kw={'width_ratios':[1.4,1]})
        from matplotlib.patches import Rectangle
        for i,c in enumerate(claims):
            word='Increase' if c['direction']=='up' else 'Decrease';color='#DCEDE5' if word=='Increase' else '#EBE1F0'
            for j,condition in enumerate([None,'ordinary','specific']):
                text=word if condition is None else f"{word}: {c['groups'][condition]['same_direction']}/30\nAssessed: {c['groups'][condition]['assessed_effects']}/30"
                left.add_patch(Rectangle((j-.48,i-.44),.96,.88,facecolor=color,edgecolor='white'))
                left.text(j,i,text,ha='center',va='center',fontsize=10)
            for condition,offset in [('ordinary',-.18),('specific',.18)]:
                count=c['groups'][condition]['task_rule_same_direction']
                right.barh(i+offset,count,height=.3,color=COLORS[condition],label=REQUESTS[condition] if i==0 else None)
                right.text(count+.4,i+offset,f'{count}/30',va='center',fontsize=9)
        labels=[c.get('gene') or c['feature_id'] for c in claims]
        left.set(xticks=[0,1,2],xticklabels=['Original\npublication','General\nrequest','Detailed\ninstructions'],yticks=range(n),yticklabels=labels,xlim=(-.6,2.6),ylim=(n-.5,-.7),title='A. Published and agent directions')
        left.tick_params(length=0);left.spines[['left','bottom']].set_visible(False)
        right.set(yticks=range(n),yticklabels=labels,ylim=(n-.5,-.7),xlim=(0,36),xlabel='Analyses meeting the task DEG rule',title='B. Same direction AND task DEG rule')
        right.legend(loc='upper center',bbox_to_anchor=(.5,-.14),frameon=False,ncol=2,fontsize=9)
        fig.tight_layout(rect=[0,.06,1,1])
    else:
        fig=plt.figure(figsize=(14,8));grid=fig.add_gridspec(2,2,height_ratios=[1,.55],hspace=.6)
        source=direct_array([r['lfc'] for r in d['rows']])
        xx=[];yy=[]
        for c in ['ordinary','specific']:
            y=direct_array(d['groups'][c]['median_lfc']);valid=np.isfinite(source)&np.isfinite(y)
            xx.extend(source[valid]);yy.extend(y[valid])
        xmargin=(max(xx)-min(xx))*.05;ymargin=(max(yy)-min(yy))*.05
        for j,c in enumerate(['ordinary','specific']):
            ax=fig.add_subplot(grid[0,j]);agent=direct_array(d['groups'][c]['median_lfc']);valid=np.isfinite(source)&np.isfinite(agent)
            x,y=source[valid],agent[valid];same=np.sign(x)==np.sign(y)
            ax.scatter(x[same],y[same],s=7,color='#7D9F90',alpha=.45,linewidths=0,rasterized=True)
            ax.scatter(x[~same],y[~same],s=9,color='#C36B32',alpha=.6,linewidths=0,rasterized=True)
            ax.axvline(0,color='#65727B',lw=.8);ax.axhline(0,color='#65727B',lw=.8)
            ax.set(title=f"{'A' if j==0 else 'B'}. {REQUESTS[c]} ({int(valid.sum()):,} shared genes)",xlabel='Published log2 of the average patient ratio',ylabel='Agent median fitted log2 fold change',xlim=(min(xx)-xmargin,max(xx)+xmargin),ylim=(min(yy)-ymargin,max(yy)+ymargin))
            available=np.array(d['groups'][c]['n_lfc'])[valid]
            ax.text(.03,.97,f'Medians; {int(available.min())}–{int(available.max())} available runs/gene',transform=ax.transAxes,va='top',fontsize=9)
        ax=fig.add_subplot(grid[1,:]);positive=d['run_metrics'][0]['published_label_positive']
        for j,c in enumerate(['ordinary','specific']):
            rows=[r for r in d['run_metrics'] if r['condition_id']==c]
            for key,offset,label,color in [('label_recovered_q05',-.17,'Agent adjusted p < 0.05','#368467'),('label_recovered_common',.17,'Agent adjusted p < 0.05 and twofold','#246B8E')]:
                count=float(np.mean([r[key] for r in rows]));ax.barh(j+offset,count,height=.3,color=color,label=label if j==0 else None)
                ax.text(count+20,j+offset,f'{count:,.1f}',va='center',fontsize=10)
        ax.axvline(positive,color='#555E64',ls='--')
        ax.set(title=f'C. Recovery of {positive:,} genes labeled differentially expressed in the source',yticks=[0,1],yticklabels=['General request','Detailed instructions'],xlabel='Mean number recovered per actual analysis',xlim=(0,positive*1.12));ax.invert_yaxis()
        ax.legend(frameon=False,ncol=2,loc='upper center',bbox_to_anchor=(.5,-.35),fontsize=10)
        fig.subplots_adjust(left=.1,right=.97,bottom=.16,top=.94)
    # Save without another automatic layout pass; the arranged legend needs its space.
    for extension in ['png','svg','pdf']:
        fig.savefig(FIGURES/f'{sid}_paper_agent_comparison.{extension}',dpi=180,bbox_inches='tight')
    display(Image(filename=str(FIGURES/f'{sid}_paper_agent_comparison.png')));plt.close(fig)

def direct_summary_table(sid):
    d=direct_comparisons[sid]
    def mean_range(condition,key):
        vals=[r[key] for r in d['run_metrics'] if r['condition_id']==condition and r[key] is not None]
        if not vals:return 'Unavailable'
        return f'{np.mean(vals):,.1f} (range {min(vals):,}–{max(vals):,})'
    if d['kind']=='numerical':
        total=d['run_metrics'][0]['paper_degs']
        rows=[{'Comparison':'DEGs under the common rule','Original publication':f'{total:,} within {d["source_rows"]:,} reported rows',
               'General request':'See recovery categories below','Detailed instructions':'See recovery categories below'}]
        for key,label in [('recovered','Published DEG recovered in the same direction'),('not_called','Published DEG assessed but not called'),('unassessed','Published DEG unavailable to the agent'),('opposite','Published DEG called in the opposite direction'),('agent_only_assessable','Agent DEG, but reported source values fail the common rule'),('agent_positive_paper_unavailable','Agent DEG, but the source decision is unavailable'),('agent_positive_not_reported','Agent DEG absent from the published table: no comparison possible')]:
            rows.append({'Comparison':label,'Original publication':'',**{REQUESTS[c]:mean_range(c,key) for c in ['ordinary','specific']}})
        table(rows)
    if d['claims']:
        rows=[]
        for c in d['claims']:
            p=c.get('paper_values');direction='Increase' if c['direction']=='up' else 'Decrease'
            original=f"{direction}; log2 change {value(p['lfc'])}; adjusted p {value(p['q'])}" if p else direction+'; no compatible numerical DE table for this claim'
            if not p and c.get('published_other_statistic'):
                original=f"{direction}; published treatment p {c['published_other_statistic']['value']} across both times. This is not an adjusted p-value for the agents' one-time comparison."
            row={'Gene':c.get('gene') or c['feature_id'],'Original publication':original}
            for condition in ['ordinary','specific']:
                g=c['groups'][condition];row[REQUESTS[condition]]=f"Median log2 change {value(g['lfc']['median'])}; median adjusted p {value(g['q']['median'])}; same direction {g['same_direction']}/30; task rule {g['task_rule_same_direction']}/30"
            rows.append(row)
        table(rows)
    if d['run_metrics']:
        details('Every actual run: publication-comparison counts and coverage',d['run_metrics'],as_table=True)

def direct_gene_rows(sid, query):
    d=direct_comparisons[sid]
    if d['kind']=='named':
        raise ValueError('This study has named claims only; use its visible comparison table above.')
    output=[]
    for i,r in enumerate(d['rows']):
        if query.casefold() not in (r['feature_id']+' '+str(r['gene'])).casefold():continue
        item={'Gene':r['gene'],'Identifier':r['feature_id'],
              'Original published effect (average ratio on log2 scale for Wenric)':r['lfc'],
              'Original adjusted p':r['q']}
        if d['kind']=='ratios':item['Original DEG label']=r['published_status']
        for condition in ['ordinary','specific']:
            g=d['groups'][condition];prefix=REQUESTS[condition]
            item[prefix+' — median effect']=g['median_lfc'][i]
            item[prefix+' — median adjusted p']=g['median_q'][i]
            item[prefix+' — available effect / adjusted p']=f"{g['n_lfc'][i]}/30; {g['n_q'][i]}/30"
            item[prefix+' — same direction as source']=f"{g['n_same_direction'][i]}/30"
            item[prefix+' — task DEG rule']=f"{g['n_common_de'][i]}/30"
        output.append(item)
    return output
'''
