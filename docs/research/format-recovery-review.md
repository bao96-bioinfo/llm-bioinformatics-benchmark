# Format-recovery implementation review

A fresh, read-only whole-change review examined commit `0fa074a` against the format-recovery design and plan before any scientific continuation. The reviewer used software fixtures and made no model calls or Docker analyses. No critical issue was found; three important issues were reproduced and corrected:

1. **Initial-source mutation during preflight.** Initial failed transcript/workspace trees are now hashed into the immutable policy before access checks, verified afterward and before reservation, and retained across restarts. The regression changes either transcript guidance or a workspace file during preflight and proves zero model calls and no reservation, including after restart.
2. **Frozen-source drift after preflight.** Post-preflight binding verification now reruns complete frozen-release validation, including scientific software hashes. The regression makes the release invalid during preflight and proves that the first scientific call is prevented.
3. **Infrastructure failure at the final action slot.** Eligibility now checks remaining accepted actions. The original infrastructure diagnostic is preserved, action-budget exhaustion is recorded, and no empty recovery round is reserved. Other cases can continue.

Each regression was observed failing against the reviewed implementation, then passing after its fix. The full suite is the final regression gate. The reviewer declined no areas as outside scope. A documentation statement about 37 responses was also qualified: it bounds an uninterrupted finalized continuation chain; discarded interrupted rounds can add physical calls while still consuming the five-round allowance.

Additional checks: the real dry run verified 780 scheduled identities, with 666 completed and 114 eligible format failures; the replay-only notebook executed 11 code cells in a fresh interpreter; a temporary six-case software fixture exercised actual exports and generated 14 PNGs with no model calls. Frozen scientific code, original attempts and original result exports remain unchanged.

This is an engineering review of recovery controls, not an independent scientific review of the analyses. The [recovery procedure](format-only-recovery.md) defines how to distinguish the strict baseline from format-assisted outcomes and how to replay each case.
