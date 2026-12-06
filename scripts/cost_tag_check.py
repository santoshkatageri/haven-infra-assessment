"""
B2, part 2 — implement the cost-tagging check.

Read fixtures/plan.json for the shape of a `terraform show -json` plan: a `resource_changes`
list, where each entry has a `type`, an `address`, and `change.after`.

Implement check_plan() so it:
  - Looks at every resource whose `change.actions` includes "create" or "update". A replace
    shows up as ["delete", "create"], so it counts. Skip everything else: "no-op", "read" and
    a pure "delete".
  - Only checks resources that can carry tags. An entry is taggable when `change.after` has a
    `tags` key (its value may be null or {}). An entry with no `tags` key, such as a lifecycle
    configuration, is not taggable and must not be flagged.
  - Reads a resource's effective tags from `tags_all` when that key is present, and from `tags`
    otherwise (provider default_tags only show up in `tags_all`).
  - Fails (returns a non-zero exit code) if the effective tags are missing `landlord_account_id`
    or it is blank. That tag identifies the real billing unit, per README.md's domain model —
    not whatever tag the resource happens to already carry.
  - Is idempotent: running this twice against the same plan file produces the same result,
    with no duplicate output and no flipped pass/fail.
  - Prints which specific resource address(es) are missing the tag.

Run manually: python scripts/cost_tag_check.py fixtures/plan.json
"""
import hashlib
import json
import sys
from dataclasses import dataclass

TAG = "landlord_account_id"
CHECKED_ACTIONS = {"create", "update"}

EXIT_PASS = 0
EXIT_VIOLATIONS = 1
EXIT_INVALID_PLAN = 2


class PlanError(ValueError):
    """The plan can't be read or doesn't have the shape `terraform show -json` produces."""


@dataclass(frozen=True)
class Violation:
    address: str
    reason: str


@dataclass(frozen=True)
class PlanResult:
    plan_sha256: str
    checked: int
    violations: list[Violation]

    @property
    def passed(self) -> bool:
        return not self.violations


def evaluate(raw: bytes) -> PlanResult:
    """
    Check the bytes of a `terraform show -json` plan. Shared by the CLI and the MCP tool.
    Raises PlanError if the bytes aren't a valid plan.
    """
    try:
        plan = json.loads(raw)
    except ValueError as e:  # json.JSONDecodeError and UnicodeDecodeError are ValueErrors
        raise PlanError(f"not valid JSON: {e}") from e
    violations, checked = _evaluate(plan)
    return PlanResult(hashlib.sha256(raw).hexdigest(), checked, violations)


def find_violations(plan: dict) -> list[Violation]:
    """
    Every taggable create/update resource whose effective tags lack a usable
    landlord_account_id, one entry per address, sorted by address.

    Pure function of the plan: no state is kept between runs, so the same plan always gives
    the same list. Raises PlanError if the plan is malformed.
    """
    violations, _ = _evaluate(plan)
    return violations


def check_plan(plan_path: str) -> int:
    """
    Returns an exit code: 0 if every taggable resource being created/changed has a non-blank
    `landlord_account_id`, non-zero otherwise (1 = violations, 2 = invalid or unreadable plan).
    """
    try:
        with open(plan_path, "rb") as f:
            raw = f.read()
    except OSError as e:
        print(f"cost_tag_check: cannot read plan {plan_path}: {e}", file=sys.stderr)
        return EXIT_INVALID_PLAN

    try:
        result = evaluate(raw)
    except PlanError as e:
        print(f"cost_tag_check: invalid plan {plan_path}: {e}", file=sys.stderr)
        return EXIT_INVALID_PLAN

    # Idempotency key: the SHA-256 of the plan file's bytes. Same bytes -> same findings.
    print(f"cost_tag_check plan={plan_path} plan_sha256={result.plan_sha256}")
    for v in result.violations:
        print(f"FAIL {v.address} ({v.reason})")

    if result.violations:
        print(f"FAIL: {len(result.violations)} of {result.checked} taggable create/update "
              f"resource(s) missing a valid {TAG} tag")
        return EXIT_VIOLATIONS
    print(f"PASS: all {result.checked} taggable create/update resource(s) carry {TAG}")
    return EXIT_PASS


def _evaluate(plan) -> tuple[list[Violation], int]:
    if not isinstance(plan, dict):
        raise PlanError("top level is not a JSON object")
    changes = plan.get("resource_changes")
    if not isinstance(changes, list):
        raise PlanError("'resource_changes' is missing or not a list")

    found: dict[str, Violation] = {}  # keyed by address, so a repeated entry reports once
    checked: set[str] = set()
    for index, rc in enumerate(changes):
        address, actions, after, after_unknown = _parse_entry(index, rc)
        if not CHECKED_ACTIONS.intersection(actions):
            continue  # no-op, read, pure delete
        if not _is_taggable(after, after_unknown):
            continue
        checked.add(address)
        reason = _tag_problem(after, after_unknown)
        if reason and address not in found:
            found[address] = Violation(address, reason)

    return [found[a] for a in sorted(found)], len(checked)


def _parse_entry(index, rc):
    if not isinstance(rc, dict):
        raise PlanError(f"resource_changes[{index}] is not an object")
    address = rc.get("address")
    if not isinstance(address, str) or not address:
        raise PlanError(f"resource_changes[{index}] has no address")
    change = rc.get("change")
    if not isinstance(change, dict):
        raise PlanError(f"{address}: 'change' is missing or not an object")
    actions = change.get("actions")
    if not isinstance(actions, list) or not all(isinstance(a, str) for a in actions):
        raise PlanError(f"{address}: 'change.actions' is not a list of strings")
    after = change.get("after")
    if after is not None and not isinstance(after, dict):
        raise PlanError(f"{address}: 'change.after' is not an object")
    after_unknown = change.get("after_unknown")
    if not isinstance(after_unknown, dict):
        after_unknown = {}  # absent, or a bare bool for non-object values: nothing per-key
    return address, actions, after or {}, after_unknown


def _is_taggable(after: dict, after_unknown: dict) -> bool:
    # A `tags` key, even null or {}, means the resource type supports tags. When the whole
    # tags map is computed, terraform leaves it out of `after` and marks it in after_unknown.
    return "tags" in after or "tags" in after_unknown


def _tag_problem(after: dict, after_unknown: dict) -> str | None:
    source = "tags_all" if ("tags_all" in after or "tags_all" in after_unknown) else "tags"

    unknown = after_unknown.get(source)
    if unknown is True or (isinstance(unknown, dict) and unknown.get(TAG) is True):
        return f"{TAG} unresolved until apply (computed {source})"

    tags = after.get(source) or {}
    if not isinstance(tags, dict):
        return f"{source} is not a map"
    if TAG not in tags:
        return f"{TAG} missing from {source}"
    value = tags[TAG]
    if not isinstance(value, str) or not value.strip():
        return f"{TAG} blank or not a string in {source}"
    return None


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: python scripts/cost_tag_check.py <plan.json>", file=sys.stderr)
        sys.exit(EXIT_INVALID_PLAN)
    sys.exit(check_plan(sys.argv[1]))
