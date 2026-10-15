# Public original breast-cancer benchmark archive

This derived archive retains all 182 initial attempts for seven selected model
configurations, including failed and unscored attempts. It also retains 52 failed
Kimi and GLM API attempts so the original nine-profile replay remains complete;
these auxiliary attempts are not part of the selected seven-profile scientific
audit. Its registry retains all 598 planned slots and configuration/availability
states for 23 profiles.

Exact public user messages, public assistant replies, accepted analysis actions,
scientific observations, statuses, scores, method details and complete saved
gene-wise fit tables are retained. Mappings connect immutable rows to displayed
identifiers. Fits and mappings use deterministic gzip and are deduplicated by
uncompressed byte identity. Recompression changes compressed byte hashes, not
table contents; the original and exported hashes are recorded separately.

Provider response bodies, raw API requests, native streams, session homes, private
reasoning and credentials are not included. The exporter never parses those
excluded transport files. Their byte hashes identify originals retained locally;
they do not let a portable rerun independently verify the unpublished raw files.
Native-tool figures use a frozen episode-level public audit summary, rather than
claiming a new audit of private streams. Prior authored-system checks are clearly
identified as prior checks.

`load_public_archive.py` returns public batches, a (model, case) episode cache,
native episode summaries and an export-integrity audit. Use the cache's
`analysis_path`, because fits are content-addressed rather than duplicated in
each case directory. Public checksums verify only this export. The raw transport
hash checks in the old loader must be replaced with that explicit check.

The archive contains the model's final saved numerical state. In the documented
Claude sensitivity-fit case, that state differs from the primary analysis stated
in its public answer. The public diagnosis retains this distinction; do not
silently promote the last saved fit to the primary scientific conclusion.

No models were called during export. Original files were not changed.
