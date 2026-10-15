# Frozen public metadata snapshot

`GSE103001_family.soft.txt.gz` is a lossless compressed copy of the original GEO full-text response used by both notebooks. The original source is:

https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE103001&targ=all&form=text&view=full

The decoded file must match SHA256 `ffc8ad5760885c5b72ac44f4b63e9bbd797d217e6db0a82b27b90ec152a65503` and contains 7,129,109 bytes. The downloader and inline notebook code check this hash before using it.

The live text endpoint returned truncated responses during release validation. An alternative GEO export had different bytes. This snapshot preserves the original source instead of silently accepting a changed export or disabling its checksum. Source counts and the Ensembl annotation are downloaded separately from their official URLs.
