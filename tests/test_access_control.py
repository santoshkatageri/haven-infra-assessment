"""
Write tests here proving:
  1. A PropertyManager scoped to la-001 (pm-001) is DENIED access to la-002's tenant's
     screening report (rep-002).
  2. The same PropertyManager (pm-001) IS allowed access to their own account's screening
     report (rep-001).

Use the `property_managers`, `properties`, `tenants`, and `screening_reports` fixtures from
conftest.py — don't re-invent the seed data here.
"""
import pytest

from app.access_control import can_access_screening_report
from app.models import Property, Tenant


def by_id(records, record_id):
    return next(r for r in records if r.id == record_id)


# --- Required by the brief -------------------------------------------------------------


def test_manager_is_denied_report_under_another_landlord_account(
    property_managers, properties, tenants, screening_reports
):
    pm_a = by_id(property_managers, "pm-001")  # la-001
    report_b = by_id(screening_reports, "rep-002")  # ten-002 -> prop-002 -> la-002

    assert not can_access_screening_report(
        pm_a, report_b, properties=properties, tenants=tenants
    )


def test_manager_is_allowed_report_under_own_landlord_account(
    property_managers, properties, tenants, screening_reports
):
    pm_a = by_id(property_managers, "pm-001")  # la-001
    report_a = by_id(screening_reports, "rep-001")  # ten-001 -> prop-001 -> la-001

    assert can_access_screening_report(
        pm_a, report_a, properties=properties, tenants=tenants
    )


# --- The boundary is the landlord account, in both directions ---------------------------


@pytest.mark.parametrize(
    "manager_id, report_id, expected",
    [
        ("pm-001", "rep-001", True),   # la-001 -> prop-001
        ("pm-001", "rep-003", True),   # la-001 -> prop-003: a second property, same account
        ("pm-001", "rep-002", False),  # la-002
        ("pm-002", "rep-002", True),   # la-002 -> prop-002
        ("pm-002", "rep-001", False),  # la-001
        ("pm-002", "rep-003", False),  # la-001
    ],
)
def test_every_seeded_manager_report_pair(
    manager_id, report_id, expected, property_managers, properties, tenants, screening_reports
):
    manager = by_id(property_managers, manager_id)
    report = by_id(screening_reports, report_id)

    assert (
        can_access_screening_report(manager, report, properties=properties, tenants=tenants)
        is expected
    )


# --- Fail closed ---------------------------------------------------------------------------


def test_denied_when_tenant_is_missing(property_managers, properties, tenants, screening_reports):
    pm = by_id(property_managers, "pm-001")
    report = by_id(screening_reports, "rep-001")
    tenants_without_ten_001 = [t for t in tenants if t.id != "ten-001"]

    assert not can_access_screening_report(
        pm, report, properties=properties, tenants=tenants_without_ten_001
    )


def test_denied_when_property_is_missing(
    property_managers, properties, tenants, screening_reports
):
    pm = by_id(property_managers, "pm-001")
    report = by_id(screening_reports, "rep-001")
    properties_without_prop_001 = [p for p in properties if p.id != "prop-001"]

    assert not can_access_screening_report(
        pm, report, properties=properties_without_prop_001, tenants=tenants
    )


def test_denied_when_tenant_id_is_ambiguous(
    property_managers, properties, tenants, screening_reports
):
    # A second ten-001 record pointing at la-002's property: we can't tell which is real.
    pm = by_id(property_managers, "pm-001")
    report = by_id(screening_reports, "rep-001")
    duplicate = Tenant(id="ten-001", name="duplicate", property_id="prop-002")

    assert not can_access_screening_report(
        pm, report, properties=properties, tenants=[*tenants, duplicate]
    )


def test_denied_when_property_id_is_ambiguous(
    property_managers, properties, tenants, screening_reports
):
    pm = by_id(property_managers, "pm-001")
    report = by_id(screening_reports, "rep-001")
    duplicate = Property(id="prop-001", landlord_account_id="la-002", address="duplicate")

    assert not can_access_screening_report(
        pm, report, properties=[*properties, duplicate], tenants=tenants
    )


def test_follows_current_property_ownership(
    property_managers, properties, tenants, screening_reports
):
    # ASK.md #1: access follows the property's current landlord account.
    pm_a = by_id(property_managers, "pm-001")
    report = by_id(screening_reports, "rep-001")
    prop_001_moved_to_la_002 = [
        Property(id=p.id, landlord_account_id="la-002", address=p.address)
        if p.id == "prop-001"
        else p
        for p in properties
    ]

    assert not can_access_screening_report(
        pm_a, report, properties=prop_001_moved_to_la_002, tenants=tenants
    )


def test_denied_when_actor_is_not_a_property_manager(
    tenants, properties, screening_reports
):
    # A Tenant has no landlord_account_id; only PropertyManagers are granted access here.
    actor = by_id(tenants, "ten-001")
    report = by_id(screening_reports, "rep-001")

    assert not can_access_screening_report(
        actor, report, properties=properties, tenants=tenants
    )
