"""Lossless staging of screened public sources; no model execution or DE refit."""
import csv
import gzip
import hashlib
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path


def xlsx_rows(path, sheet=1):
    ns = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with zipfile.ZipFile(path) as z:
        strings = [''.join(e.itertext()) for e in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si', ns)] if 'xl/sharedStrings.xml' in z.namelist() else []
        out = []
        for row in ET.fromstring(z.read(f'xl/worksheets/sheet{sheet}.xml')).findall('.//m:sheetData/m:row', ns):
            values = []
            for c in row:
                letters = re.match('[A-Z]+', c.attrib['r'])[0]
                index = 0
                for letter in letters:
                    index = index * 26 + ord(letter) - 64
                values.extend([''] * (index - len(values)))
                value = c.find('m:v', ns)
                value = value.text if value is not None else ''.join(c.itertext())
                if c.get('t') == 's': value = strings[int(value)]
                values[index-1] = value
            out.append(values)
    return out


def xlsx_nontext_cells(path, column_index, sheet=1):
    """Locate numeric/error cells in a text annotation column without guessing labels."""
    ns = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    out = {}
    with zipfile.ZipFile(path) as z:
        styles = ET.fromstring(z.read('xl/styles.xml')).find('m:cellXfs', ns)
        for row in ET.fromstring(z.read(f'xl/worksheets/sheet{sheet}.xml')).findall('.//m:sheetData/m:row', ns):
            for cell in row:
                address = cell.attrib['r']
                letters = re.match('[A-Z]+', address)[0]
                index = 0
                for letter in letters:
                    index = index * 26 + ord(letter) - 64
                if index - 1 != column_index or cell.get('t') in {'s', 'inlineStr', 'str'}:
                    continue
                stored = cell.findtext('m:v', default='', namespaces=ns)
                if not stored:
                    continue
                style_id = cell.get('s', '0')
                out[int(address[len(letters):])] = {
                    'cell': address, 'stored_value': stored,
                    'xml_type': cell.get('t', 'n'), 'style_id': style_id,
                    'number_format_id': styles[int(style_id)].get('numFmtId', '0'),
                }
    return out

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "data/publication-expansion/screening-metabolic-001"


def read_rows(path, sep="\t", encoding="utf-8"):
    with gzip.open(path, "rt", encoding=encoding, newline="") if str(path).endswith(".gz") else open(path, encoding=encoding, newline="") as handle:
        rows = [r for r in csv.reader(handle, delimiter=sep) if r]
    assert len({len(r) for r in rows}) == 1
    return rows[0], rows[1:]


def write_rows(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def soft_samples(path):
    samples = []
    for block in path.read_text().split("^SAMPLE = ")[1:]:
        sample = {"sample_id": block.splitlines()[0], "characteristics": {}}
        for line in block.splitlines():
            if line.startswith("!Sample_title = "):
                sample["title"] = line.split(" = ", 1)[1]
            elif line.startswith("!Sample_description = "):
                sample["description"] = line.split(" = ", 1)[1]
            elif line.startswith("!Sample_characteristics_ch1 = "):
                key, value = line.split(" = ", 1)[1].split(": ", 1)
                sample["characteristics"][key] = value
        samples.append(sample)
    return samples


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def record_validation(directory, countrows, pubrows, source_files, mapping):
    assert len(countrows) == len(set(r[0] for r in countrows))
    assert len(pubrows) == len(set(r[0] for r in pubrows))
    assert all(float(v).is_integer() and float(v) >= 0 for r in countrows for v in r[1:])
    for row in pubrows:
        for value in row[2:]:
            assert value == "NA" or 0 <= float(value) <= 1
    validation = {
        "count_rows": len(countrows), "count_samples": len(countrows[0]) - 1,
        "counts_unique_nonnegative_integer": True,
        "publication_rows": len(pubrows),
        "publication_nonmissing": {name: sum(r[i] != "NA" for r in pubrows) for i, name in enumerate(["feature_id", "log2_fold_change", "p_value", "adjusted_p_value"])},
        "publication_padj_ge_005": sum(r[3] != "NA" and float(r[3]) >= .05 for r in pubrows),
        "matched_publication_features": len({r[0] for r in countrows} & {r[0] for r in pubrows}),
        "source_hashes": {p.name: sha256(p) for p in source_files},
        "staged_hashes": {name: sha256(directory / name) for name in ["counts.tsv", "samples.tsv", "annotation.tsv", "publication.tsv", "spec.json"]},
        "conversion_mapping": mapping,
        "no_statistical_refit_or_model_call": True,
    }
    (directory / "validation.json").write_text(json.dumps(validation, indent=2) + "\n")
    print(directory.name, json.dumps({k: validation[k] for k in ["count_rows", "count_samples", "publication_rows", "publication_nonmissing", "matched_publication_features"]}))


def stage_gse138419():
    directory = BASE / "GSE138419"
    countfile = directory / "GSE138419_Chow_raw.txt.gz"
    pubfile = directory / "GSE138419_Chow_diffOutput.txt.gz"
    h, counts = read_rows(countfile)
    ph, pub = read_rows(pubfile)
    samples = {s["title"]: s for s in soft_samples(directory / "samples.soft.txt") if "Chow" in s["title"]}
    sampleids = [samples[name]["sample_id"] for name in h[8:]]
    countrows = [[r[0]] + r[8:] for r in counts]
    pubrows = [[r[0]] + [v or "NA" for v in r[-3:]] for r in pub]
    write_rows(directory / "counts.tsv", ["feature_id"] + sampleids, countrows)
    write_rows(directory / "publication.tsv", ["feature_id", "log2_fold_change", "p_value", "adjusted_p_value"], pubrows)
    write_rows(directory / "annotation.tsv", ["feature_id", "gene_name"], [[r[0], r[7].split("|")[0] or "NA"] for r in counts])
    metadata = []
    for name in h[8:]:
        sample = samples[name]
        c = sample["characteristics"]
        condition = "E06_scFv_Ldlr_KO" if "E06Ldlr" in name else "Ldlr_KO"
        metadata.append([sample["sample_id"], condition, sample["sample_id"], c["genotype"], c["diet"], c["strain"], "male", "liver"])
    write_rows(directory / "samples.tsv", ["sample_id", "condition", "biological_unit", "genotype", "diet", "strain", "sex", "tissue"], metadata)
    columns = {
        "sample_id": "Public sample accession, matching the count-matrix column.",
        "condition": "Genotype group: Ldlr_KO or E06_scFv_Ldlr_KO.",
        "biological_unit": "Individual mouse represented by the corresponding sample accession.",
        "genotype": "Genotype string supplied with the sample.",
        "diet": "All selected mice received chow.",
        "strain": "Mouse strain supplied with the sample.",
        "sex": "Male; the study's animal description states that all experimental mice were male.",
        "tissue": "Liver tissue.",
    }
    (directory / "metadata_dictionary.json").write_text(json.dumps(columns, indent=2) + "\n")
    spec = {
        "study_id": "GSE138419", "title": "Neutralization of Oxidized Phospholipids Ameliorates Non-alcoholic Steatohepatitis",
        "doi": "10.1016/j.cmet.2019.10.014", "paper_url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC7028360/",
        "condition_a": "Ldlr_KO", "condition_b": "E06_scFv_Ldlr_KO", "effect_orientation": "condition_b / condition_a",
        "baseline_design": "~ condition", "paired": False, "columns": columns,
        "unavailable_information": ["Individual age at RNA collection", "Litter and cage identities", "Processing or sequencing batch identities"],
        "publication_effect_type": "Reported HOMER/DESeq2 signed log2 fold change; shrinkage not specified in the paper or deposit.",
        "publication_rule": {"q": 0.05, "lfc": 0.585, "p_field": "adjusted_p_value", "strict_effect": True},
        "publication_rule_note": "Methods state -p-adj 0.05 and -log2 fold 0.585 for 1.5-fold; results use fold change >1.5 and adjusted p <0.05.",
        "publication_method": "STAR mapping to mm10; HOMER analyzeRepeats with -condenseGenes, -noadj, -count exons; DESeq2 through HOMER getDiffExpression.pl. The deposited raw file contains exact nonnegative integers. No original analysis code repository was identified in the paper.",
        "source_urls": ["https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE138419", "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE138nnn/GSE138419/suppl/GSE138419_Chow_raw.txt.gz", "https://ftp.ncbi.nlm.nih.gov/geo/series/GSE138nnn/GSE138419/suppl/GSE138419_Chow_diffOutput.txt.gz", "https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_xml/PMC7028360/unicode"],
        "eligibility": {"published": True, "bulk_gene_counts": True, "independent_replicates_per_group": [3, 3], "full_exported_table": True, "full_tested_table": True, "full_table_evidence": "The deposited HOMER/DESeq2 output includes all 24,940 raw-count feature IDs, including nonsignificant rows and 7,271 missing effects. The source uses p=1 and adjusted p=1 for some no-count/missing-effect genes; all source rows and placeholders are retained without significance filtering.", "count_rows": 24940, "publication_rows": 24940, "contrast": "E06-scFvLdlr-/- versus Ldlr-/- on chow; supplementary Figure S3 comparator", "selection_basis": "Data and full numerical table availability; no agent or reference fit was run.", "caveats": ["HOMER supplies p=1 and adjusted p=1 for some genes with missing effect; these source values are preserved.", "The AMLN arm has only two Ldlr-/- mice and is excluded.", "Animals are described as littermates/cagemates, but no recoverable pairing identities are published; no pairing is invented."]},
    }
    (directory / "spec.json").write_text(json.dumps(spec, indent=2) + "\n")
    record_validation(directory, countrows, pubrows, [countfile, pubfile, directory / "samples.soft.txt", directory / "series.self.txt", directory / "PMC7028360.bioc.xml"], {"count_columns": dict(zip(h[8:], sampleids)), "gene_id": "ID copied unchanged; HOMER condensed-gene RefSeq representative", "gene_name": "First pipe-delimited token from original Annotation/Divergence", "effect_column": "L vs. E Log2 Fold Change, preserved as E06-scFvLdlr-/- over Ldlr-/-", "raw_p_column": "L vs. E p-value", "adjusted_p_column": "L vs. E adj. p-value", "blank_lines": "Empty physical lines were removed; all 24,940 data rows retained.", "rounding": "None"})


def write_spec(directory, spec):
    (directory / 'spec.json').write_text(json.dumps(spec, indent=2) + '\n')
    (directory / 'metadata_dictionary.json').write_text(json.dumps(spec['columns'], indent=2) + '\n')


def stage_gse314128():
    d = BASE / 'GSE314128'
    cf = d / 'GSE314128_counts.csv.gz'; pf = d / 'GSE314128_CCvEC.csv.gz'
    h, cr = read_rows(cf, ','); ph, pr = read_rows(pf, ',')
    samples = soft_samples(d / 'series.soft.txt')
    smap = {}
    for s in samples:
        trt = s['characteristics']['treatment']
        prefix = {'Monolayer':'EC','No-contact Coculture':'NC','Contact Coculture':'CC'}[trt]
        smap[prefix + s['title'][-1]] = s
    sids = [smap[x]['sample_id'] for x in h[1:]]
    pub = [[r[0],r[ph.index('log2FoldChange')],r[ph.index('pvalue')],r[ph.index('padj')]] for r in pr]
    # Establish that the journal supplement and GEO are the same complete export.
    journal = xlsx_rows(d / 'BLOOD_BLD-2025-032905-mmc4.xlsx',3)[2:]
    assert len(journal) == len(pub)
    assert [r[0] for r in journal] == [r[0] for r in pub]
    for a,b in zip(journal,pub):
        assert all(abs(float(a[i])-float(b[j])) <= 1e-12 * max(1,abs(float(b[j]))) for i,j in [(2,1),(5,2),(6,3)])
    normalized = xlsx_rows(d / 'BLOOD_BLD-2025-032905-mmc4.xlsx',1)[2:]
    nmap = {r[0]:r for r in normalized}
    # Same baseMean over the nine original normalized libraries, not a six-library subset.
    assert all(abs(sum(map(float,nmap[r[0]][1:10])) / 9 - float(r[1])) < 1e-6 * max(1,float(r[1])) for r in pr)
    anno = {r[0]:r[-1] for r in normalized}
    write_rows(d/'counts.tsv',['feature_id']+sids,cr)
    write_rows(d/'publication.tsv',['feature_id','log2_fold_change','p_value','adjusted_p_value'],pub)
    write_rows(d/'annotation.tsv',['feature_id','gene_name'],[[r[0],anno.get(r[0]) or 'NA'] for r in cr])
    cols = {'sample_id':'Public sample accession matching a count column.', 'condition':'Endothelial culture setting: Monolayer, Contact, or No_contact.', 'biological_unit':'Separately deposited endothelial culture replicate; donor identities are unavailable.', 'cell_type':'Human coronary artery endothelial cells.', 'culture_setting':'Deposited description of contact with coronary artery smooth muscle cells.', 'species':'Homo sapiens.', 'endothelial_culture_days':'Three days from endothelial seeding to collection; the medium was changed on day two.'}
    rows=[]
    for name in h[1:]:
        s=smap[name];trt=s['characteristics']['treatment'];cond={'Monolayer':'Monolayer','No-contact Coculture':'No_contact','Contact Coculture':'Contact'}[trt]
        rows.append([s['sample_id'],cond,s['sample_id'],s['characteristics']['cell type'],trt,'Homo sapiens','3'])
    write_rows(d/'samples.tsv',list(cols),rows)
    spec={'study_id':'GSE314128','title':'Arterial iron regulates vasodilation during anemia via endothelial holo-α-globin','doi':'10.1182/blood.2025032905','paper_url':'https://pmc.ncbi.nlm.nih.gov/articles/PMC13675883/','condition_a':'Monolayer','condition_b':'Contact','effect_orientation':'condition_b / condition_a','baseline_design':'~ condition','paired':False,'columns':cols,'unavailable_information':['Donor identities, age, and sex','Culture lot and passage per sample','Experiment-day and sequencing-batch identities','Whether replicate indices share donors or processing batches across conditions'],'publication_effect_type':'Reported DESeq2 log2FoldChange; shrinkage not stated. Signed values preserved unchanged.','publication_rule':{'q':.05,'lfc':0,'p_field':'adjusted_p_value','strict_effect':False},'publication_rule_note':'Supplemental Methods specifies adjusted p < 0.05 without a fold-change cutoff.','publication_method':'STAR 2.7.9a hg38; featureCounts Subread; DESeq2 1.34.0; org.Hs.eg.db symbols. The journal contact/monolayer table and deposited CCvEC export agree numerically. The common baseMean equals the mean of all nine normalized libraries in Supplemental Table 26, establishing the three-condition fitting cohort. No author code repository identified.','source_urls':['https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE314128','https://ftp.ncbi.nlm.nih.gov/geo/series/GSE314nnn/GSE314128/suppl/GSE314128_counts.csv.gz','https://ftp.ncbi.nlm.nih.gov/geo/series/GSE314nnn/GSE314128/suppl/GSE314128_CCvEC.csv.gz','https://www.ebi.ac.uk/europepmc/webservices/rest/PMC13675883/supplementaryFiles'],'eligibility':{'published':True,'bulk_gene_counts':True,'independent_replicates_per_group':[3,3],'full_tested_table':True,'full_table_evidence':'Supplemental Table 28 and deposited CCvEC export each have exactly 14,478 gene rows and agree for all effects/raw p/adjusted p. There are 12,183 nonsignificant adjusted-p rows, including values near 1. This is the complete authors-exported adjusted-tested family, not a significant-gene list. The source table has no NA values; omitted low-count/independent-filtered genes are not imputed.','count_rows':len(cr),'publication_rows':len(pub),'fitting_cohort':'All nine libraries retained: 3 monolayer, 3 contact and 3 no-contact; one target contrast contact versus monolayer.','selection_basis':'Availability of integer counts and matching complete journal/GEO numerical export; no model fitted.','caveats':['Culture replicate accessions are separate experimental libraries; donor independence is not documented.','Normalized source table has 17,136 genes whereas the complete contact/monolayer export has 14,478; any independently filtered raw-p rows absent from the export remain absent.','The first title cell of Supplemental Table 28 erroneously says Table 6, but worksheet name, methods list and numerical match identify it as Table 28.']}}
    write_spec(d,spec)
    record_validation(d,cr,pub,[cf,pf,d/'series.soft.txt',d/'PMC13675883.xml',d/'BLOOD_BLD-2025-032905-mmc1.pdf',d/'BLOOD_BLD-2025-032905-mmc4.xlsx'],{'count_columns':{name:smap[name]['sample_id'] for name in h[1:]},'feature_id':'Ensembl identifiers copied exactly','gene_name':'Supplemental Table 26 symbol by exact Ensembl ID; unknown retained NA','publication_columns':{'log2FoldChange':'log2_fold_change','pvalue':'p_value','padj':'adjusted_p_value'},'journal_GEO_all_values_agree':True,'baseMean_all_nine_normalized_libraries_agree':True,'rounding':'None'})


def stage_gse189600():
    d=BASE/'GSE189600';cf=d/'GSE189600_liver_rawread_counts.csv.gz';pf=d/'GSE189600_liver_Deseq2_output.csv.gz'
    h,cr=read_rows(cf,',');ph,pr=read_rows(pf,',');ids={r[0] for r in cr}
    from collections import defaultdict
    names=defaultdict(set);symbol_to_ids=defaultdict(set)
    gtf=d/'Mus_musculus.GRCm38.102.gtf.gz'
    with gzip.open(gtf,'rt') as f:
        for line in f:
            if line.startswith('#'):continue
            fields=line.split('\t')
            if fields[2]!='gene':continue
            attributes=dict(re.findall(r'(\w+) "([^"]*)"',fields[8]));gid=attributes.get('gene_id');name=attributes.get('gene_name')
            if gid not in ids or not name:continue
            names[gid].add(name)
            rname=re.sub('[^0-9A-Za-z._]','.',name)
            if re.match(r'^(?:[0-9]|\.[0-9])',rname):rname='X'+rname
            if rname in {'if','else','repeat','while','function','for','in','next','break','TRUE','FALSE','NULL','Inf','NaN','NA','NA_integer_','NA_real_','NA_complex_','NA_character_'}:rname+='.'
            symbol_to_ids[rname].add(gid)
    pub=[];mapping=[]
    for r in pr:
        found=symbol_to_ids[r[0]];fid=next(iter(found)) if len(found)==1 else 'unmapped_publication_symbol:'+r[0]
        mapping.append([r[0],fid,'unique_GRCm38_102_R_syntactic_symbol' if len(found)==1 else 'unresolved_preserved',','.join(sorted(found)) or 'NA'])
        pub.append([fid,r[2] or 'NA',r[5] or 'NA',r[6] or 'NA'])
    write_rows(d/'publication_identifier_mapping.tsv',['original_publication_symbol','staged_feature_id','mapping_status','candidate_ensembl_ids'],mapping)
    ss={s['title']:s for s in soft_samples(d/'samples.soft.txt') if s['title'].startswith('RNA-seq_')}
    smap={name:ss['RNA-seq_'+('GFP' if name.startswith('AAVGFP') else 'Ephb2')+'_liver_rep'+name[-1]] for name in h[1:]}
    sids=[smap[name]['sample_id'] for name in h[1:]]
    write_rows(d/'counts.tsv',['feature_id']+sids,cr)
    write_rows(d/'publication.tsv',['feature_id','log2_fold_change','p_value','adjusted_p_value'],pub)
    write_rows(d/'annotation.tsv',['feature_id','gene_name'],[[r[0],next(iter(names[r[0]])) if len(names[r[0]])==1 else 'NA'] for r in cr])
    cols={'sample_id':'Public sample accession matching a count column.','condition':'AAV8-TBG-GFP control or AAV8-TBG-Ephb2 expression group.','biological_unit':'Individual mouse represented by the sample accession.','tissue':'Whole liver.','strain':'Mouse strain in deposited metadata.','sex':'Male, as stated for all animal experiments.','age_at_injection_weeks':'Eight weeks at tail-vein injection.','days_after_injection':'Seven days after injection.','diet':'Standard mouse chow.','treatment':'Injected vector in the deposited metadata.'}
    rows=[]
    for name in h[1:]:
        s=smap[name];c=s['characteristics'];rows.append([s['sample_id'],'Ephb2' if 'Ephb2' in name else 'GFP',s['sample_id'],c['tissue'],c['strain'],'male','8','7','standard chow',c['treatment']])
    write_rows(d/'samples.tsv',list(cols),rows)
    spec={'study_id':'GSE189600','title':'Hepatocytes demarcated by EphB2 contribute to the progression of nonalcoholic steatohepatitis','doi':'10.1126/scitranslmed.adc9653','paper_url':'https://pmc.ncbi.nlm.nih.gov/articles/PMC10234568/','condition_a':'GFP','condition_b':'Ephb2','effect_orientation':'condition_b / condition_a','baseline_design':'~ condition','paired':False,'columns':cols,'unavailable_information':['Litter and cage identities','Processing and sequencing batch identities','Pairing identifiers; no pairing is inferred'],'publication_effect_type':'Deposited DESeq2 log2FoldChange; version and shrinkage unspecified.','publication_rule':{'q':.1,'lfc':.5,'p_field':'adjusted_p_value','strict_effect':True},'publication_rule_note':'Figure 5B legend explicitly defines padj<0.1 and abs(log2FC)>0.5.','publication_method':'STAR 2.5.4 --quantMode GeneCounts on mm10; DESeq2. GEO deposits the unfiltered named DESeq2 result table. No author code repository identified. The deposited counts use Ensembl IDs whereas results use R-syntactic symbols; only exact unique symbol matches to the independent Ensembl GRCm38 release102 GTF are reconciled; no association-based or effect-based mapping.','source_urls':['https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE189600','https://ftp.ncbi.nlm.nih.gov/geo/series/GSE189nnn/GSE189600/suppl/GSE189600_liver_rawread_counts.csv.gz','https://ftp.ncbi.nlm.nih.gov/geo/series/GSE189nnn/GSE189600/suppl/GSE189600_liver_Deseq2_output.csv.gz','https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi/BioC_xml/PMC10234568/unicode','https://ftp.ensembl.org/pub/release-102/gtf/mus_musculus/Mus_musculus.GRCm38.102.gtf.gz'],'eligibility':{'published':True,'bulk_gene_counts':True,'independent_replicates_per_group':[3,3],'full_tested_table':True,'full_table_evidence':'All 16,977 deposited DESeq2-result rows retained, including nonsignificant p/q near1 and NA adjusted p. No significant-only filtering. This exceeds the 153 DEGs in the paper figure and contains the original baseMean, log2FoldChange, lfcSE, stat, pvalue and padj columns.','count_rows':len(cr),'publication_rows':len(pub),'exact_mapped_publication_rows':sum(not r[0].startswith('unmapped_') for r in pub),'unresolved_publication_rows':sum(r[0].startswith('unmapped_') for r in pub),'selection_basis':'Public raw counts and full statistical export; no fitted benchmark result considered.','caveats':['121 publication symbols are unresolved or ambiguous under the independent reference annotation and retained with an explicit unmapped namespace rather than discarded or guessed.','R syntactic conversion replaces punctuation with dots and prefixes leading numbers by X; make.unique suffix ambiguities are not inferred.','Original mapping annotation release is not specified; the harmonization reference is separately documented and is not claimed as the authors original reference.']}}
    write_spec(d,spec)
    record_validation(d,cr,pub,[cf,pf,gtf,d/'samples.soft.txt',d/'series.self.txt',d/'PMC10234568.bioc.xml'],{'count_columns':{name:smap[name]['sample_id'] for name in h[1:]},'count_feature_id':'Original Ensembl ID copied exactly','publication_identifier_mapping':'publication_identifier_mapping.tsv; exact unique GTF symbol after deterministic R syntactic conversion only','unmapped_publication_rows':'All retained under unmapped_publication_symbol: prefix','publication_columns':{'log2FoldChange':'log2_fold_change','pvalue':'p_value','padj':'adjusted_p_value'},'rounding':'None'})


def stage_ckd():
    d=BASE/'CKD_SKELETAL_2026';src=d/'S1_File.xlsx';data=xlsx_rows(src);h,rows=data[0],data[1:]
    indices=[i for i,x in enumerate(h) if x.endswith('_count')];sids=[h[i][:-6] for i in indices]
    cr=[[r[0]]+[r[i] for i in indices] for r in rows]
    pub=[[r[0]]+[r[h.index(key)] or 'NA' for key in ['log2FoldChange','pvalue','padj']] for r in rows]
    write_rows(d/'counts.tsv',['feature_id']+sids,cr)
    write_rows(d/'publication.tsv',['feature_id','log2_fold_change','p_value','adjusted_p_value'],pub)
    gene_index=h.index('gene_name')
    nontext=xlsx_nontext_cells(src,gene_index)
    assert len(nontext)==22 and all(c['number_format_id']=='17' for c in nontext.values())
    annotation=[];unavailable=[];source_hash=sha256(src)
    for worksheet_row,r in enumerate(rows,start=2):
        cell=nontext.get(worksheet_row)
        if cell:
            assert r[gene_index]==cell['stored_value']
            annotation.append([r[0],'NA'])
            unavailable.append([r[0],src.name,'CKDvsControl_deg',cell['cell'],cell['stored_value'],cell['xml_type'],cell['style_id'],cell['number_format_id'],source_hash,'Non-text Excel date-formatted gene_name cell; original symbol unavailable, no conversion guessed'])
        else:
            annotation.append([r[0],r[gene_index] or 'NA'])
    write_rows(d/'annotation.tsv',['feature_id','gene_name'],annotation)
    write_rows(d/'annotation_unavailable.tsv',['feature_id','source_file','source_worksheet','source_cell','source_stored_value','source_xml_type','source_style_id','source_number_format_id','source_sha256','reason'],unavailable)
    cols={'sample_id':'Participant sample identifier from the public source workbook.','condition':'CKD (chronic kidney disease) or Healthy_control.','biological_unit':'Independent participant represented by the sample identifier.','tissue':'Vastus lateralis skeletal muscle biopsy.','species':'Homo sapiens.','fasting_state':'Fasted at biopsy collection.','biopsy_method':'Micro biopsy for CKD; open biopsy during benign intramuscular lipoma removal for controls.'}
    meta=[[s,'CKD' if s.startswith('EXT') else 'Healthy_control',s,'vastus lateralis skeletal muscle','Homo sapiens','fasted','micro biopsy' if s.startswith('EXT') else 'open biopsy'] for s in sids]
    write_rows(d/'samples.tsv',list(cols),meta)
    spec={'study_id':'CKD_SKELETAL_2026','title':'Transcriptomic suppression of immune and ECM stability in skeletal muscle of patients with chronic kidney disease','doi':'10.1371/journal.pone.0328947','paper_url':'https://pmc.ncbi.nlm.nih.gov/articles/PMC12931797/','geo_url':None,'data_url':'https://github.com/emmawatson0604/CKD-vs-Healthy-control-RNA-seq-data','condition_a':'Healthy_control','condition_b':'CKD','effect_orientation':'condition_b / condition_a','baseline_design':'~ condition','paired':False,'columns':cols,'unavailable_information':['Individual age, sex, ethnicity, physical activity, eGFR, haemoglobin, albumin and comorbidities; only group summaries are supplied','Matching-pair identities; one planned control failed RNA quality control','RNA extraction and sequencing batch identities'],'publication_effect_type':'Original author workbook log2FoldChange; shrinkage not stated.','publication_rule':{'q':.05,'lfc':1,'p_field':'adjusted_p_value','strict_effect':False},'publication_rule_note':'Methods and Figure2 use FDR<0.05 and absolute log2FC>=1; a later ORA sentence writes >1.','publication_method':'HISAT2 2.2.1 hg38; featureCounts 2.01 raw counts; DESeq2 1.38.0 with design ~condition, no extra covariates, BH correction. Article directly links the author repository workbook. No analysis code supplied in that repository.','source_urls':['https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0328947','https://github.com/emmawatson0604/CKD-vs-Healthy-control-RNA-seq-data','https://raw.githubusercontent.com/emmawatson0604/CKD-vs-Healthy-control-RNA-seq-data/main/S1%20File.xlsx','https://www.ebi.ac.uk/europepmc/webservices/rest/PMC12931797/fullTextXML'],'eligibility':{'published':True,'bulk_gene_counts':True,'independent_replicates_per_group':[9,10],'full_tested_table':True,'full_table_evidence':'The author-linked full RNA-seq workbook contains 31,148 unique gene rows, all 19 raw integer count columns, and complete log2FoldChange/pvalue/padj columns. It includes non-significant rows up to p/q1 and genes with zero counts; every row retained. It is the full exported table, not the 76-DEG list.','count_rows':len(cr),'publication_rows':len(pub),'selection_basis':'Direct public author workbook with integer counts and complete numbers; no statistical refit.','caveats':['The article states that 14,506 genes passed QC/test filtering, while the linked workbook exports 31,148 rows including source placeholders. The original workbook values are preserved; reported manuscript counts are not used to filter the export.','Samples were selected as matched controls but matching identifiers are unavailable; the paper explicitly fits unpaired ~condition.','Biopsy method is fully confounded with condition; it is supplied as genuine metadata but cannot be separately estimated in a full-rank additive design.']}}
    spec['eligibility']['annotation_unavailable_rows']=len(unavailable)
    spec['eligibility']['caveats'].append('22 gene_name cells are numeric Excel date-formatted source cells; their symbols are unavailable and staged as NA. Original cell coordinates, serial values and source style information remain in the private annotation_unavailable.tsv sidecar; no dates are converted to inferred symbols.')
    write_spec(d,spec)
    record_validation(d,cr,pub,[src,d/'PMC12931797.xml'],{'count_columns':{h[i]:h[i][:-6] for i in indices},'feature_id':'Original gene_id Ensembl identifier copied unchanged','gene_name':'Only original text gene_name values retained; 22 Excel date-formatted numeric cells set to NA with original values and provenance in annotation_unavailable.tsv','publication_columns':{'log2FoldChange':'log2_fold_change','pvalue':'p_value','padj':'adjusted_p_value'},'xlsx_conversion':'Stored count/statistic XML numeric lexical values preserved; no new rounding or averaging; date-formatted gene-name cells are not interpreted as symbols','sample_mapping':'EXT-labelled patient samples and HC-labelled healthy controls in the author workbook; 10 and9 match manuscript cohort sizes'})
    validation=json.loads((d/'validation.json').read_text())
    validation['staged_hashes']['annotation_unavailable.tsv']=sha256(d/'annotation_unavailable.tsv')
    validation['annotation_unavailable_rows']=len(unavailable)
    (d/'validation.json').write_text(json.dumps(validation,indent=2)+'\n')


def stage_gse193544():
    d=BASE/'GSE193544';cf=d/'GSE193544_Fleig_EC_Rbpj_KO_featureCounts.txt.gz';pf=d/'41467_2022_29701_MOESM4_ESM.xlsx'
    h,raw=read_rows(cf);table=xlsx_rows(pf);ph=table[1];pr=table[2:]
    assert ph[4]=='log2(FC) KO vs CTRL' and ph[7:9]==['P-value','P-adj']
    cr=[[r[0]]+r[2:] for r in raw]
    pub=[[r[0]]+[r[i] or 'NA' for i in [4,7,8]] for r in pr]
    assert {r[0] for r in cr}=={r[0] for r in pub}
    ss={s['description']:s for s in soft_samples(d/'samples.soft.txt')}
    smap={name:ss[name.rsplit('_',1)[0]] for name in h[2:]};sids=[smap[name]['sample_id'] for name in h[2:]]
    write_rows(d/'counts.tsv',['feature_id']+sids,cr)
    write_rows(d/'publication.tsv',['feature_id','log2_fold_change','p_value','adjusted_p_value'],pub)
    write_rows(d/'annotation.tsv',['feature_id','gene_name'],[[r[0],r[1] or 'NA'] for r in raw])
    cols={'sample_id':'Public sample accession matching a count column.','condition':'Rbpj_EC_KO or Control endothelial genotype group.','biological_unit':'Individual mouse ID in the deposited sample description.','genotype':'Cre/Rbpj genotype supplied with the sample.','mouse_line':'Deposited mouse line description.','age':'Deposited age at tissue collection: 21 weeks.','sex':'Male, stated for all experiments in the paper.','tissue':'Kidney.','cell_type':'Sorted endothelial cells.','treatment':'All mice received five 1.5 mg tamoxifen intraperitoneal doses at age 8 weeks.'}
    meta=[]
    for name in h[2:]:
        s=smap[name];c=s['characteristics']
        meta.append([s['sample_id'],'Rbpj_EC_KO' if name.endswith('_KO') else 'Control',s['description'],c['genotype'],c['mouse line'],c['age'],'male',c['tissue'],c['cell type'],c['treatment']])
    write_rows(d/'samples.tsv',list(cols),meta)
    missing=sum(r[1]=='NA' for r in pub)
    spec={'study_id':'GSE193544','title':'Loss of vascular endothelial notch signaling promotes spontaneous formation of tertiary lymphoid structures','doi':'10.1038/s41467-022-29701-x','paper_url':'https://pmc.ncbi.nlm.nih.gov/articles/PMC9018798/','condition_a':'Control','condition_b':'Rbpj_EC_KO','effect_orientation':'condition_b / condition_a','baseline_design':'~ condition','paired':False,'columns':cols,'unavailable_information':['Litter identities and exact matching pairs','Cage, processing and sequencing batch identities'],'publication_effect_type':'Original signed DESeq2 coefficient, explicitly labelled KO vs CTRL; effect shrinkage not specified.','publication_rule':{'q':None,'lfc':None,'p_field':None,'strict_effect':None},'publication_rule_note':'No unambiguous gene-level DESeq2 decision threshold located. The p/FDR<0.02 and370genes refer to a subsequent Qlucore Student t-test/variance-filtered PCA, and q<0.05 is stated for GSEA; neither is substituted as a DESeq2 gene-level rule.','publication_method':'nfcore/rnaseq1.4.2; Trim Galore0.6.4; STAR2.6.1d; featureCounts; GENCODE GRCm38.p6 releaseM25. DESeq2 via Galaxy Tool Version2.11.40.2 using defaults except output normalized counts=true, outliers filtering off=true and independent filtering off=true. No original analysis repository identified; the published pipeline and specific Galaxy options are documented.','source_urls':['https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE193544','https://ftp.ncbi.nlm.nih.gov/geo/series/GSE193nnn/GSE193544/suppl/GSE193544_Fleig_EC_Rbpj_KO_featureCounts.txt.gz','https://media.springernature.com/full/springer-static/esm/art%3A10.1038%2Fs41467-022-29701-x/MediaObjects/41467_2022_29701_MOESM4_ESM.xlsx','https://www.ebi.ac.uk/europepmc/webservices/rest/PMC9018798/fullTextXML'],'eligibility':{'published':True,'bulk_gene_counts':True,'independent_replicates_per_group':[3,3],'full_tested_table':True,'full_table_evidence':f'Supplementary Data1 contains every one of the55,401 raw-count gene IDs with version suffixes intact. The sheet describes absent statistics for genes with zero counts; all{missing:,} missing-effect rows remain NA. Nonsignificant rows are included, and no significance filtering was applied.','count_rows':len(cr),'publication_rows':len(pub),'selection_basis':'Primary-source count and complete numerical table availability with three explicit biological replicates per group; no model fit.','caveats':['Littermate control design is documented but exact litter/pair IDs are not; no pairing is invented.','The original gene-level DESeq2 DEG threshold is not established, so original-rule DEG concordance must be reported unavailable rather than inferred.']}}
    write_spec(d,spec)
    record_validation(d,cr,pub,[cf,pf,d/'series.self.txt',d/'samples.soft.txt',d/'PMC9018798.xml'],{'count_columns':{name:smap[name]['sample_id'] for name in h[2:]},'sample_mapping':'N2196-N2198 control andN2199-N2201 knockout; exact mouse IDs in deposited !Sample_description','feature_id':'Original versioned Ensembl IDs copied without change in both counts and publication table','gene_name':'Original count-matrix gene_name column','publication_columns':{'log2(FC) KO vs CTRL':'log2_fold_change','P-value':'p_value','P-adj':'adjusted_p_value'},'blank_statistics':'Preserved as NA, no p-value imputation','xlsx_conversion':'Stored XML numeric lexical strings retained; no new rounding'})


if __name__ == "__main__":
    stage_gse138419()
    stage_gse314128()
    stage_gse189600()
    stage_ckd()
    stage_gse193544()
