# Public source data

The notebooks use Wenric et al.'s GSE103001 breast-cancer RNA-seq data: 22 tumor samples and 22 patient-matched adjacent normal samples. Sample identities and pairing are read from the deposited GEO metadata.

Run `python scripts/download_data.py` from the repository root to download and verify the three source files. The notebooks also contain the download, checksum and data-reading implementations. No API key is required.

| File | Role |
|:--|:--|
| `wenric_2017/GSE103001_RAW.tar` | Deposited expression-count files. |
| `wenric_2017/GSE103001_family.soft.txt` | Sample descriptions, tumor/normal labels and patient pairing. |
| `wenric_2017/Homo_sapiens.GRCh37.75.gtf.gz` | Ensembl release 75 gene annotation. |

The files total about 54 MiB. Downloaded source data are excluded from Git; the downloader records their official URLs and expected SHA256 hashes. After download, the default workflow can use this local cache without network access.

The exploration summary embeds the public case records and derived results used for its other breast-cancer checks. Running that notebook regenerates their displays; it does not independently reconstruct every historical dataset or model execution. See [the evidence guide](../docs/evidence.md).
