# Adding models and providers

The active evaluation uses GPT-6.1 Sol and Claude Opus 5.5 at low/medium/xhigh. Gemini profiles and the agy adapter remain in the repository but are deferred. No Qwen or DeepSeek model identifiers, effort semantics or access routes have been assumed.

## A model served by an existing adapter

Edit `configs/clean_rerun.json`:

1. Add its exact `provider` and `model` pair to `model_catalog`, with a full label, short figure label, hex color and supported effort strings. Effort labels retain the provider's actual meaning; matching names do not imply equal computation.
2. Add one entry per requested setting to `configurations`, each with a unique safe `id`, provider, model and effort. Only this list is scheduled or called by default. Unselected candidates belong in `deferred_configurations`.
3. Check `scripts/ai4de.py status`, run the software tests, and perform new interface/access checks for the revised protocol before freezing a new schedule.

The schedule carries model display metadata into the result summary. Plot labels, colors, row counts and panel height use that metadata. The notebook reads the active list and computes run counts; it contains no fixed model matrix or required Gemini row. Old summaries preserve the metadata of their own frozen schedules.

## A new API or CLI transport

Implement the transport in a separate module under `src/ai4de/` and register a `ProviderAdapter` in `providers.py`. Its two callables are:

- `describe() -> dict`: inspect interface/version information without inference or exposing credentials.
- `invoke(configuration, prompt, directory, timeout) -> dict`: perform exactly one explicit model request, honoring the model identifier, effort and timeout. Preserve the request, original response/error and timestamps in the supplied directory before decoding. Keep credentials out of artifacts.

The existing CLI implementation is `transports.call_cli`. New API adapters may implement the same contract without a command-line wrapper. The common runner calls only `providers.call_model`; scheduling, task tools, scoring and plotting have no provider-specific execution branches.

Return the normalized fields used by the runner: `ok`, `text`, `error_kind`/`error` on failure, `configuration_hash`, `latency_seconds`, requested-versus-returned model/effort verification, native-tool verification, usage and cost when exposed. Missing telemetry stays missing. An advertised conflicting model or effort, malformed envelope, provider error or forbidden native tool must fail explicitly. A zero process exit code is not sufficient evidence of inference success. Preserve failed attempts and do not silently repair, retry, substitute a model or route to another provider.

Add boundary tests for its real documented response envelopes, malformed responses, timeouts, identity mismatch and native tools. Independently verify that it cannot use extra tools or see hidden references. The current unit test uses a clearly named software-only adapter to verify dispatch; it is not an implementation or validation of any new provider.

## Re-enabling Gemini later

Move the Argon entries from `deferred_configurations` into `configurations` only after deciding to include it again and resolving its interface controls. Keep the existing `agy` route and actual low/medium/high labels. The recorded agy check reached the requested model but advertised 60 extra native tools; the retained strict parser blocks that condition. Moving profiles alone does not certify comparability.

## Preserve experiment provenance

An active-matrix or catalog change changes the protocol hash. Build a new schedule and preflight rather than editing old run records or merging incompatible scores. The old six-configuration study and a later expanded comparison can be analyzed separately using their saved metadata. No notebook reorganization is required, but every new model still needs scientific and interface validation.
