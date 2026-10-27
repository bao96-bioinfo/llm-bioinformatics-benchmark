#!/usr/bin/env python3
"""Record a reproducible public GEO candidate frame; enrolls no studies."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
from urllib.parse import urlencode

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from ai4de.artifacts import sha256_file, utc_now, write_new_json


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',type=Path,default=ROOT/'configs/pilot_screening.json')
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--execute',action='store_true')
    args=parser.parse_args()
    config=json.loads(args.config.read_text())
    organisms=' OR '.join('"'+s+'"[ORGN]' for s in config['organisms'])
    excluded=' OR '.join(s+'[ACCN]' for s in config['excluded_accessions'])
    queries={area:('gse[ETYP] AND "expression profiling by high throughput sequencing"[GTYP] '
                  f'AND ({organisms}) AND ('+' OR '.join('"'+t+'"[All Fields]' for t in terms)+') '
                  f'AND ("1900/01/01"[PDAT] : "{config["geo_publication_cutoff"]}"[PDAT]) NOT ({excluded})')
             for area,terms in config['development_areas'].items()}
    if not args.execute:
        print(json.dumps({'status':'dry_run','queries':queries},indent=2)); return 0
    args.output.mkdir(parents=True,exist_ok=False)
    write_new_json(args.output/'search_plan.json',{'created_at':utc_now(),'config':config,'queries':queries})
    candidates=[]; records=[]
    for area,query in queries.items():
        parameters={'db':config['database'],'term':query,'retmode':'json','retmax':100000,'tool':'ai4de'}
        url='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?'+urlencode(parameters)
        path=args.output/(area+'-search.json')
        subprocess.run(['curl','--fail','--silent','--show-error','--location','--max-time','120',url,'-o',str(path)],check=True)
        result=json.loads(path.read_text())['esearchresult']
        ids=result['idlist']
        if result.get('errorlist') or len(ids)!=int(result['count']) or len(ids)!=len(set(ids)):
            raise ValueError('Search response is incomplete or has query errors; do not use a truncated candidate frame')
        ranked=sorted(ids,key=lambda uid:hashlib.sha256(f'{config["seed"]}:{area}:{uid}'.encode()).hexdigest())
        chosen=ranked[:config['candidates_per_area']]
        records.append({'area':area,'query':query,'translated_query':result['querytranslation'],
                        'count':len(ids),'response_sha256':sha256_file(path),'source_url':url,'selected_uids':chosen})
        time.sleep(.4)  # NCBI's unauthenticated request rate; no credentials needed.
        url='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?'+urlencode({'db':'gds','id':','.join(chosen),'retmode':'json','tool':'ai4de'})
        summary_path=args.output/(area+'-summary.json')
        subprocess.run(['curl','--fail','--silent','--show-error','--location','--max-time','120',url,'-o',str(summary_path)],check=True)
        summaries=json.loads(summary_path.read_text())['result']
        if set(summaries['uids'])!=set(chosen): raise ValueError('Missing candidate metadata')
        records[-1].update({'summary_source_url':url,'summary_sha256':sha256_file(summary_path)})
        for rank,uid in enumerate(chosen,1):
            record=summaries[uid]
            candidates.append({'search_area':area,'rank':rank,'uid':uid,'accession':record.get('accession'),
                               'title':record.get('title'),'summary':record.get('summary'),
                               'taxon':record.get('taxon'),'n_samples':record.get('n_samples'),
                               'pubmed_ids':record.get('pubmedids',[]),'status':'source_screening_pending',
                               'enrolled':False})
        time.sleep(.4)
    report={'created_at':utc_now(),'purpose':'candidate_search_not_enrollment','seed':config['seed'],
            'ranking':'SHA-256(seed:area:NCBI_UID) ascending; independent of model outcomes',
            'searches':records,'candidates':candidates,'n_enrolled':0}
    write_new_json(args.output/'screening.json',report)
    print(json.dumps({'report':str(args.output/'screening.json'),'candidate_rows':len(candidates),'enrolled':0}))
    return 0


if __name__=='__main__': raise SystemExit(main())
