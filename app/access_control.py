"""
B2, part 1 — implement can_access_screening_report().

Read README.md's domain model first. A ScreeningReport belongs to a Tenant, a Tenant belongs to
a Property, and a Property belongs to a LandlordAccount. A PropertyManager is scoped to exactly
one LandlordAccount.

Work out from that hierarchy which boundary actually gates access to a ScreeningReport.
"""
from app.models import PropertyManager, ScreeningReport, Property, Tenant


def can_access_screening_report(
    actor: PropertyManager,
    report: ScreeningReport,
    *,
    properties: list[Property],
    tenants: list[Tenant],
) -> bool:
    """
    actor: the PropertyManager requesting access
    report: the ScreeningReport they're trying to view
    properties: all known Property records
    tenants: all known Tenant records

    Return True if actor may view report, False otherwise. Fail closed — if anything needed to
    make this determination is missing (tenant not found, property not found), return False.
    """
    # The boundary is the LandlordAccount: report -> tenant -> property -> landlord account,
    # compared with the one account the manager is scoped to. Only a PropertyManager is
    # granted access here; any other actor type is denied.
    if not isinstance(actor, PropertyManager) or not isinstance(report, ScreeningReport):
        return False

    tenant = _exactly_one(tenants, report.tenant_id)
    if tenant is None:
        return False

    # Current ownership (ASK.md #1): whatever account the property record says owns it now.
    prop = _exactly_one(properties, tenant.property_id)
    if prop is None:
        return False

    owner = prop.landlord_account_id
    return bool(owner) and owner == actor.landlord_account_id


def _exactly_one(records, record_id):
    """The single record with this id, or None if it is missing or ambiguous (fail closed)."""
    if not record_id:
        return None
    matches = [r for r in records if r.id == record_id]
    return matches[0] if len(matches) == 1 else None
