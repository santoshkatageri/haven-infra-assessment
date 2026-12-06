# Design Notes

## B2 — idempotency key

State exactly what key your `cost_tag_check.py` uses to decide a plan has already been
checked/reported on. Use the word "idempotency" in your explanation.

**Idempotency key: the SHA-256 of the plan file's bytes (`plan_sha256`), and within one plan
the Terraform resource `address`.**

- `cost_tag_check.py` keeps no state between runs: no cache, no marker file, no network call.
  The verdict is a pure function of the plan, so re-running on an unchanged plan can't flip a
  prior result.
- Every run prints `plan_sha256=<hex>` on its first line. Identical bytes give an identical
  key and byte-identical output (exit code, lines and their order). Anything that posts the
  result (a CI comment, a ticket) can use `plan_sha256` as its idempotency key and skip a
  plan it has already reported on.
- Inside a plan, findings are keyed by `address`, de-duplicated and sorted, so a resource is
  reported once even if the plan lists it twice. The order of entries in the file doesn't change
  the output.
- The key is the file's bytes, not just their meaning: re-serialising the same plan
  (different whitespace) gives a new key but the same findings. I chose this over a canonical
  JSON hash because it's exact and simple to check by hand (`shasum -a 256 plan.json`).

## B3 — MCP wrapper

Which MCP transport did you use, and why? What can your tool access, and how did you limit
that? What input does it read that you don't control, and how do you handle it?

<!-- Your answer here -->

## Any other decision with a non-obvious alternative

- **Three exit codes, not two.** `0` = every taggable create/update resource has
  `landlord_account_id`, `1` = at least one doesn't, `2` = the plan is unreadable or malformed
  (ASK.md #4). The alternative, treating a broken plan as "no resources, pass", would let a
  bad pipeline step report a clean plan. A plan with no `resource_changes` list is also
  treated as `2`. If the product owner says an empty plan may omit that key, this should
  change to a pass.
- **Unresolved tags fail (ASK.md #5).** If `after_unknown` marks `landlord_account_id`, or
  the whole effective tag map, as computed, the resource is flagged. A plan can't prove
  billing attribution for a value that only exists after apply. When `tags_all` is computed,
  the check doesn't fall back to `tags`; it fails conservatively.
- **Access check fails closed on ambiguity**, not just on missing records: if a tenant or
  property id matches more than one record, access is denied rather than picking one.
