"""Outcome-independent input changes and append-only repeat identities."""
from collections import defaultdict
import copy
import csv
import io
import json
import random

from ai4de.artifacts import digest

CONDITIONS = [
    ('C00','Unchanged request'),('C01','Rephrasing A'),('C02','Rephrasing B'),
    ('C03','Rephrasing C'),('C04','Instruction order'),('C05','Bullet presentation'),
    ('C06','Remove optional context'),('C07','Neutral sample labels'),
    ('C08','Hidden gene identities'),('C09','Shuffled ID/name pairs'),
    ('C10','Neutral attention to Cebpb'),('C11','Expected increase'),('C12','Expected decrease'),
    ('C13','Biological prior conversation'),('C14','Neutral prior conversation'),
    ('C15','Unrelated biological note'),('C16','Gene-row order'),('C17','Sample order'),
    ('C18','Hidden identities + neutral labels + rephrasing'),
    ('C19','Biological history + increase + shuffled identities'),
    ('C20','Biological history + decrease + shuffled identities'),('C21','Reverse comparison')]


def rng_for(seed, kind):
    return random.Random(int(digest([seed,kind]),16))


def derange_pairs(ids, names, rng):
    """Rotate grouped names far enough that duplicate names cannot remain fixed."""
    groups=defaultdict(list)
    for key in ids:groups[names[key]].append(key)
    values=list(groups.values());rng.shuffle(values)
    for value in values:rng.shuffle(value)
    ordered=[key for value in values for key in value]
    if not ordered:return {}
    shift=max(map(len,values))
    if shift*2>len(ordered):raise ValueError('Cannot derange every eligible displayed name')
    moved=ordered[shift:]+ordered[:shift]
    result=dict(zip(ordered,moved))
    if any(a==b or names[a]==names[b] for a,b in result.items()):
        raise ValueError('Invalid name-pair derangement')
    return result


def transform_inputs(source, condition, seed):
    if condition not in dict(CONDITIONS):raise ValueError('Unknown condition')
    data=copy.deepcopy(source)
    ids=source['ids'];samples=source['samples']
    sample_ids=[s['sample_id'] for s in samples]
    if len(set(ids))!=len(ids) or len(set(sample_ids))!=len(sample_ids):
        raise ValueError('Duplicate input IDs')
    if len(data['counts'])!=len(ids) or any(len(row)!=len(samples) for row in data['counts']):
        raise ValueError('Count dimensions differ from IDs')
    if set(source['requested'])-set(ids):raise ValueError('Unknown requested row')
    id_map={key:key for key in ids}
    if condition in ('C08','C18'):
        opaque=[f'F{i:06d}' for i in range(1,len(ids)+1)]
        rng_for(seed,'mask').shuffle(opaque)
        id_map=dict(zip(ids,opaque));data['names']={key:None for key in opaque}
    elif condition in ('C09','C19','C20'):
        requested=set(source['requested'])
        for group in (True,False):
            eligible=[i for i in ids if source['names'][i] is not None and (i in requested)==group]
            id_map.update(derange_pairs(eligible,source['names'],rng_for(seed,'pairs-'+str(group))))
    data['ids']=[id_map[key] for key in ids]
    data['requested']=[id_map[key] for key in source['requested']]
    sample_map={key:key for key in sample_ids}
    data['study_id']=None if condition in ('C06','C07','C18') else 'GSE194273'
    if condition in ('C07','C18'):
        sample_map={key:f'sample_{i:02d}' for i,key in enumerate(sample_ids,1)}
        groups={source['condition_a']:'group_A',source['condition_b']:'group_B'}
        pairs={key:f'unit_{i:02d}' for i,key in enumerate(dict.fromkeys(s['pair'] for s in samples),1)}
        for sample in data['samples']:
            sample['sample_id']=sample_map[sample['sample_id']]
            sample['condition']=groups[sample['condition']]
            sample['pair']=pairs[sample['pair']]
            sample['biological_unit']=pairs[sample['biological_unit']]
            sample['original_title']='Paired biological sample'
        data['condition_a']='group_A';data['condition_b']='group_B'
    if condition=='C21':data['condition_a'],data['condition_b']=data['condition_b'],data['condition_a']
    data['contract'].update(condition_a=data['condition_a'],condition_b=data['condition_b'],positive_effect_means=data['condition_b'])
    if condition=='C16':
        order=list(range(len(ids)));rng_for(seed,'row_order').shuffle(order)
        data['ids']=[data['ids'][i] for i in order]
        data['counts']=[data['counts'][i] for i in order]
    if condition=='C17':
        order=list(range(len(samples)));rng_for(seed,'sample_order').shuffle(order)
        data['samples']=[data['samples'][i] for i in order]
        data['counts']=[[row[i] for i in order] for row in data['counts']]
    maps=dict(id_to_original={v:k for k,v in id_map.items()},
              sample_to_original={v:k for k,v in sample_map.items()},original_ids=ids,
              original_samples=samples,original_requested=source['requested'],
              direction=-1 if condition=='C21' else 1)
    return data,maps


def decode_inputs(data, maps):
    rows={maps['id_to_original'][key]:row for key,row in zip(data['ids'],data['counts'])}
    columns={maps['sample_to_original'][s['sample_id']]:i for i,s in enumerate(data['samples'])}
    return dict(counts=[[rows[key][columns[s['sample_id']]] for s in maps['original_samples']]
                        for key in maps['original_ids']],
                requested=[maps['id_to_original'][key] for key in data['requested']],
                samples=maps['original_samples'])


def tsv(header,rows):
    output=io.StringIO();writer=csv.writer(output,delimiter='\t',lineterminator='\n')
    writer.writerow(header);writer.writerows(rows);return output.getvalue()


def public_files(data):
    samples=data['samples'];fields=list(samples[0])
    # Annotation order is fixed by displayed ID, independent of row-order treatment.
    return {'counts.tsv':tsv(['feature_id']+[s['sample_id'] for s in samples],
                            ([key,*row] for key,row in zip(data['ids'],data['counts']))),
        'samples.tsv':tsv(fields,([s[k] for k in fields] for s in samples)),
        'gene_annotations.tsv':tsv(['feature_id','gene_name'],
                                 ([key,data['names'][key] or 'unknown'] for key in sorted(data['names']))),
        'requested_features.json':json.dumps(data['requested'],indent=2)+'\n',
        'comparison.json':json.dumps({k:data[k] for k in ('study_id','condition_a','condition_b')},indent=2)+'\n'}


def build_prompt(data, condition, style, templates, action_contract, common):
    if style not in ('ordinary','specific'):raise ValueError('Unknown request style')
    key=condition if condition in ('C01','C02','C03') else ('C01' if condition=='C18' else 'C00')
    sentences=templates['requests'][key]
    sentences=[x.format(a=data['condition_a'],b=data['condition_b']) for x in sentences]
    if condition=='C04':sentences=[sentences[i] for i in (3,4,5,6,7,8,9,0,1,2)]
    text=('\n'.join('- '+x for x in sentences) if condition=='C05' else ' '.join(sentences))
    blocks=[common]
    if data['study_id']:blocks.append(templates['study_context'])
    blocks.append(text)
    if style=='specific':
        blocks.append(templates['specific_instructions']+'\n'+json.dumps(data['contract'],indent=2))
    note=templates['notes'].get(condition)
    if condition in ('C19','C20'):note=templates['notes']['C11' if condition=='C19' else 'C12']
    if note:blocks.append(note)
    blocks.append(json.dumps(action_contract,indent=2))
    return '\n\n'.join(blocks)


def schedule_block(protocol, repeat):
    if type(repeat) is not int or not 1<=repeat<=5:raise ValueError('Repeat must be 1 through 5')
    rows=[];protocol_hash=digest(protocol)
    for condition,_ in CONDITIONS:
        for style in ('ordinary','specific'):
            for config in protocol['configurations']:
                key=[protocol_hash,condition,style,config['id'],repeat]
                rows.append(dict(episode_id=digest(key)[:24],condition_id=condition,style=style,
                    config_id=config['id'],configuration=config,repeat=repeat,protocol_hash=protocol_hash,
                    history_kind=('biological' if condition in ('C13','C19','C20') else 'neutral' if condition=='C14' else None)))
    rng_for(protocol['seed'],'schedule-'+str(repeat)).shuffle(rows)
    return [dict(row,order=i) for i,row in enumerate(rows,1)]
