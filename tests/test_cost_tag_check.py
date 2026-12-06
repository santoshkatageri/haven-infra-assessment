"""
Write tests here proving:
  1. Happy path: running the check against fixtures/plan.json flags the resources that are
     missing `landlord_account_id` and passes the rest. Work out the right result for every
     entry in the fixture from the rules in scripts/cost_tag_check.py.
  2. Idempotency: running the check twice against the same plan file produces the same
     result both times, with no duplicated output.

Use a test double / your own in-memory plan dict where you don't need a real file on disk —
you don't need to shell out to the real script for every case.
"""
import copy
import hashlib
import json
from pathlib import Path

import pytest

from scripts.cost_tag_check import check_plan, find_violations

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "plan.json"

# Worked out by hand from the rules in the script's docstring, entry by entry.
FIXTURE_FLAGGED = {
    "aws_s3_bucket.listing_media",  # create, tags only carry tenant_id
    "aws_lambda_function.mls_feed_sync",  # create, tags {}
    "aws_s3_bucket.scratch",  # create, tags null (taggable, no tags)
}
FIXTURE_NOT_FLAGGED = {
    "aws_s3_bucket.landlord_media[0]",  # create, landlord_account_id set
    "aws_lambda_function.screening_report_export",  # update, landlord_account_id set
    "aws_lambda_function.report_worker",  # replace (delete+create), set
    "aws_s3_bucket.audit_logs",  # tags {} but tags_all has it (provider default_tags)
    "aws_s3_bucket_lifecycle_configuration.listing_media_archive",  # no tags key: not taggable
    "aws_lambda_function.legacy_exporter",  # pure delete
    "aws_lambda_function.notifier",  # no-op
}


# --- In-memory plan builders (the test double: no terraform, no AWS) -------------------------


def change(address, actions, after, after_unknown=None, rtype="aws_s3_bucket"):
    entry = {
        "address": address,
        "type": rtype,
        "name": address.split(".")[-1],
        "change": {"actions": actions, "after": after},
    }
    if after_unknown is not None:
        entry["change"]["after_unknown"] = after_unknown
    return entry


def plan(*entries):
    return {"format_version": "1.2", "resource_changes": list(entries)}


def flagged(p):
    return {v.address for v in find_violations(p)}


def write_plan(tmp_path, p, name="plan.json"):
    path = tmp_path / name
    path.write_text(json.dumps(p))
    return path


# --- 1. Happy path against the real fixture --------------------------------------------------


def test_fixture_flags_exactly_the_untagged_resources(capsys):
    code = check_plan(str(FIXTURE))
    out = capsys.readouterr().out

    assert code == 1
    for address in FIXTURE_FLAGGED:
        assert address in out
    for address in FIXTURE_NOT_FLAGGED:
        assert address not in out


def test_fixture_violations_from_parsed_dict():
    assert flagged(json.loads(FIXTURE.read_text())) == FIXTURE_FLAGGED


# --- 2. Idempotency ---------------------------------------------------------------------------


def test_rerun_on_unchanged_plan_gives_identical_result(capsys):
    first_code = check_plan(str(FIXTURE))
    first = capsys.readouterr()
    second_code = check_plan(str(FIXTURE))
    second = capsys.readouterr()

    assert first_code == second_code == 1
    assert first.out == second.out
    assert first.err == second.err


def test_each_flagged_address_is_reported_once(capsys):
    check_plan(str(FIXTURE))
    out = capsys.readouterr().out

    for address in FIXTURE_FLAGGED:
        assert sum(line.split()[1:2] == [address] for line in out.splitlines()) == 1


def test_duplicate_entries_for_one_address_are_reported_once(tmp_path, capsys):
    entry = change("aws_s3_bucket.dup", ["create"], {"tags": {}})
    path = write_plan(tmp_path, plan(entry, copy.deepcopy(entry)))

    assert check_plan(str(path)) == 1
    out = capsys.readouterr().out
    assert out.count("aws_s3_bucket.dup") == 1


def test_output_carries_plan_sha256_as_idempotency_key(capsys):
    check_plan(str(FIXTURE))
    out = capsys.readouterr().out

    digest = hashlib.sha256(FIXTURE.read_bytes()).hexdigest()
    assert f"plan_sha256={digest}" in out


def test_passing_plan_stays_passing_on_rerun(tmp_path, capsys):
    path = write_plan(
        tmp_path,
        plan(change("aws_s3_bucket.ok", ["create"], {"tags": {"landlord_account_id": "la-001"}})),
    )

    assert check_plan(str(path)) == 0
    first = capsys.readouterr().out
    assert check_plan(str(path)) == 0
    assert capsys.readouterr().out == first


# --- Generic parsing: an edited copy of the fixture ---------------------------------------


def test_edited_copy_of_fixture_is_judged_on_its_own_content(tmp_path, capsys):
    edited = json.loads(FIXTURE.read_text())
    by_address = {rc["address"]: rc for rc in edited["resource_changes"]}

    # Fix one that used to fail, break one that used to pass, add resource types the
    # fixture never had.
    by_address["aws_s3_bucket.listing_media"]["change"]["after"]["tags"] = {
        "landlord_account_id": "la-001",
        "tenant_id": "ten-001",
    }
    by_address["aws_s3_bucket.landlord_media[0]"]["change"]["after"]["tags"] = {
        "tenant_id": "ten-001"
    }
    edited["resource_changes"] += [
        change("aws_dynamodb_table.leases", ["create"], {"name": "leases", "tags": {}},
               rtype="aws_dynamodb_table"),
        change("aws_sqs_queue.screening", ["update"],
               {"name": "screening", "tags": {"landlord_account_id": "la-002"}},
               rtype="aws_sqs_queue"),
        change("module.billing.aws_kms_key.this[\"la-002\"]", ["delete", "create"],
               {"tags": None, "tags_all": {"landlord_account_id": "la-002"}},
               rtype="aws_kms_key"),
    ]
    path = write_plan(tmp_path, edited, name="plan-edited.json")

    assert check_plan(str(path)) == 1
    out = capsys.readouterr().out
    assert flagged(edited) == {
        "aws_s3_bucket.landlord_media[0]",
        "aws_lambda_function.mls_feed_sync",
        "aws_s3_bucket.scratch",
        "aws_dynamodb_table.leases",
    }
    reported = {line.split()[1] for line in out.splitlines() if line.startswith("FAIL ")}
    assert reported == flagged(edited)  # listing_media, now fixed, is no longer reported


def test_fixing_every_violation_in_a_copy_passes(tmp_path):
    edited = json.loads(FIXTURE.read_text())
    for rc in edited["resource_changes"]:
        after = rc["change"]["after"]
        if after and "tags" in after and "tags_all" not in after:
            after["tags"] = {"landlord_account_id": "la-001"}
    path = write_plan(tmp_path, edited)

    assert check_plan(str(path)) == 0


# --- Rules from the docstring ---------------------------------------------------------------


@pytest.mark.parametrize(
    "actions, expected_checked",
    [
        (["create"], True),
        (["update"], True),
        (["delete", "create"], True),
        (["create", "delete"], True),
        (["no-op"], False),
        (["read"], False),
        (["delete"], False),
    ],
)
def test_only_create_and_update_actions_are_checked(actions, expected_checked):
    p = plan(change("aws_s3_bucket.x", actions, {"tags": {}}))
    assert (flagged(p) == {"aws_s3_bucket.x"}) is expected_checked


@pytest.mark.parametrize(
    "after, expected_flagged",
    [
        ({"bucket": "b"}, False),  # no tags key: not taggable
        ({"tags": None}, True),
        ({"tags": {}}, True),
        ({"tags": {"tenant_id": "ten-001"}}, True),  # tenant_id is the wrong key
        ({"tags": {"landlord_account_id": "la-001"}}, False),
    ],
)
def test_taggable_means_after_has_a_tags_key(after, expected_flagged):
    assert bool(flagged(plan(change("aws_s3_bucket.x", ["create"], after)))) is expected_flagged


def test_tags_all_takes_precedence_over_tags():
    # Provider default_tags land only in tags_all.
    ok = change("aws_s3_bucket.ok", ["create"],
                {"tags": {}, "tags_all": {"landlord_account_id": "la-001"}})
    # tags_all is the effective set; a value only in tags doesn't count when tags_all lacks it.
    bad = change("aws_s3_bucket.bad", ["create"],
                 {"tags": {"landlord_account_id": "la-001"}, "tags_all": {"other": "x"}})

    assert flagged(plan(ok, bad)) == {"aws_s3_bucket.bad"}


@pytest.mark.parametrize("value", ["", "   ", "\t\n", None, 42, ["la-001"], {"id": "la-001"}])
def test_blank_or_non_string_values_fail(value):
    # ASK.md #3
    p = plan(change("aws_s3_bucket.x", ["create"], {"tags": {"landlord_account_id": value}}))
    assert flagged(p) == {"aws_s3_bucket.x"}


def test_violation_says_why():
    p = plan(
        change("aws_s3_bucket.missing", ["create"], {"tags": {"tenant_id": "t"}}),
        change("aws_s3_bucket.blank", ["create"], {"tags": {"landlord_account_id": " "}}),
    )
    reasons = {v.address: v.reason for v in find_violations(p)}

    assert "missing" in reasons["aws_s3_bucket.missing"]
    assert "blank" in reasons["aws_s3_bucket.blank"]


# --- Unresolved (computed) tag values: ASK.md #5 ---------------------------------------------


@pytest.mark.parametrize(
    "after, after_unknown",
    [
        # The tag value itself is computed: terraform omits it from after, marks it unknown.
        ({"tags": {}}, {"tags": {"landlord_account_id": True}}),
        # The whole tags_all map is computed.
        ({"tags": {}}, {"tags_all": True}),
        # tags is entirely computed: it is absent from after but the resource is taggable.
        ({"bucket": "b"}, {"tags": True}),
    ],
)
def test_unresolved_landlord_tag_is_a_violation(after, after_unknown):
    p = plan(change("aws_s3_bucket.x", ["create"], after, after_unknown))
    violations = find_violations(p)

    assert [v.address for v in violations] == ["aws_s3_bucket.x"]
    assert "unresolved" in violations[0].reason


def test_unknown_other_tag_does_not_matter():
    p = plan(change("aws_s3_bucket.x", ["create"],
                    {"tags": {"landlord_account_id": "la-001"}},
                    {"tags": {"build_sha": True}}))
    assert flagged(p) == set()


# --- Invalid plans fail explicitly: ASK.md #4 ------------------------------------------------


@pytest.mark.parametrize(
    "content",
    [
        "{not json",
        "[]",
        json.dumps({"format_version": "1.2"}),
        json.dumps({"resource_changes": {"not": "a list"}}),
        json.dumps({"resource_changes": ["not an object"]}),
        json.dumps({"resource_changes": [{"address": "a.b", "change": {"actions": "create"}}]}),
        json.dumps({"resource_changes": [{"change": {"actions": ["create"], "after": {}}}]}),
    ],
)
def test_invalid_plan_exits_2_with_a_diagnostic(tmp_path, capsys, content):
    path = tmp_path / "plan.json"
    path.write_text(content)

    assert check_plan(str(path)) == 2
    captured = capsys.readouterr()
    assert captured.err.strip()
    assert "PASS" not in captured.out


def test_missing_plan_file_exits_2(tmp_path, capsys):
    assert check_plan(str(tmp_path / "nope.json")) == 2
    assert "nope.json" in capsys.readouterr().err
