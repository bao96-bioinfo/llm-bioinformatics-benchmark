# GSE271603: original author DEG retrieval, updated 4 November 2026

**The publisher inventory is now resolved: its complete five-file supplement package contains no numerical DEG table.** The user confirmed four PDFs and one MP4 and supplied `/Users/jingxuan.bao/Downloads/ScienceDirect_files_04Nov2026_22-21-45.188`. All five original files were copied without alteration to `incoming/user_supplied_2026-11-04/`; source and destination SHA-256 values match.

The four supplied PDFs exactly match the earlier verified publisher downloads:

| Publisher filename suffix | Bytes | SHA-256 | Content |
| --- | ---: | --- | --- |
| `mmc1.pdf` | 6,483,220 | `42b0bfd93bbce1eeae1dda2db24c820fb27cc88c722fc7fc39ebc77c6d8a0535` | Figure S1: gating and vascular-permeability assays |
| `mmc2.pdf` | 1,617,641 | `cb56e7e27e12f7657bb943e189118659a8b64110e6c64fdf8ece310ba2c90be7` | Figure S2: vascular and immune measurements |
| `mmc3.pdf` | 1,588,787 | `0e3b874cffbf367e28d459ea01cc0023ec955f76c842735aec345344df69c2cf` | Figure S3: CD27/IgA assays and selected marker-expression heatmap |
| `mmc4.pdf` | 1,710,238 | `5b156df6f4d3b630d7c984b7b947c1061e6dd827a0cd5b78d36eda20eba06483` | Figure S4: B-cell depletion assays |

Each PDF is one page. Direct checks of the supplied PDFs found no `/Names /EmbeddedFiles`, catalog `/AF` associated files, or `/FileAttachment` annotations. The earlier text and whole-page visual inspections therefore apply to these identical originals, with no concealed result attachment.

The fifth file, **`1-s2.0-S0896841124001264-mmc5.mp4`**, is 3,130,227 bytes, with SHA-256 `72b362e7ac31be53542205cbbd996e7a45c27c581b380bd000e10611d557e637`. AVFoundation reports a duration of **17.04 seconds**, resolution **786 × 524**, nominal frame rate **7.042253 fps**, and no audio track. Five representative frames at 0, 4.26, 8.52, 12.78 and 16.614 seconds show a rotating 3D fluorescence reconstruction. This matches **Movie S1 / Figure 3B**: VEGFR2-positive intestinal vessels in green and LYVE-1-positive structures/cells in red, illustrating perivascular positioning in EAE mice at 7 DPI. It is microscopy imagery, not a numerical gene table. Metadata and inspected frames are in `inspection/`.

The [GEO supplementary filelist](https://ftp.ncbi.nlm.nih.gov/geo/series/GSE271nnn/GSE271603/suppl/filelist.txt) contains 12 per-sample count files, not fitted DEG results. The main paper’s Figure 5D supplies ten named gene directions but no precise effect/raw-p/adjusted-p table. Its positive plotted effects mean enrichment in LYVE-1-positive cells, opposite the task’s negative/positive contrast. No plot coordinates or fitted statistics were reconstructed.

The earlier [ScienceDirect](https://www.sciencedirect.com/science/article/pii/S0896841124001264) HTTP 403, Elsevier FULL XML HTTP 401, and SERVAL-to-IRIS HTML challenge responses remain preserved as automated retrieval history. They no longer leave a publisher inventory question open: the user-supplied complete package resolves it. The previous guessed `mmc5.pdf` was the wrong extension; the actual fifth supplement is the inspected MP4. **No further manual inventory check or re-download of these five files is requested.**

The scientifically missing input remains an original author numerical Figure 5D export with gene identifier, fitted effect, raw p and adjusted p. That output is absent from the verified publisher package and was not located in the other checked public sources; no deposited filename or download URL is known. `retrieval.json` records `publisher_inventory_resolved: true` and the full user-package evidence. Old receipts and all access-failure evidence are retained. No fitting, model runs, author contact, or frozen-record changes were performed.

Original downloads and detailed local inspection files are under `data/publication_results/GSE271603/`.
