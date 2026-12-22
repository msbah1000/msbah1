"""Module: services.
"""
from django.core.exceptions import ValidationError
from .models import CodingBlockTemplate, AccountingDimension

DIMENSION_FIELDS = (
    "fund", "programme", "project", "function", "economic",
    "funding_source", "location", "cost_centre", "counterparty",
)

def validate_dimension_value(value, expected_type, organization=None):
    """validate dimension value."""
    if value is None:
        return
    if value.dimension_type != expected_type:
        raise ValidationError(f"{value} is not a {expected_type} classification.")
    if organization and value.organization_id not in {None, organization.pk}:
        raise ValidationError(
            f"{expected_type.replace('_',' ').title()} belongs to another Business Entity."
        )

def validate_coding_block(*, account, organization, module=None, transaction_type=None, **dimensions):
    """validate coding block."""
    errors = {}

    for field in DIMENSION_FIELDS:
        value = dimensions.get(field)
        try:
            validate_dimension_value(value, field, organization)
        except ValidationError as exc:
            errors[field] = exc.messages[0]

    account_requirements = {
        "fund": account.requires_fund,
        "programme": account.requires_programme,
        "project": account.requires_project,
        "function": account.requires_function,
        "economic": account.requires_economic,
        "funding_source": account.requires_funding_source,
        "location": account.requires_location,
        "cost_centre": account.requires_cost_centre,
    }

    template = None
    if module and transaction_type:
        template = CodingBlockTemplate.objects.filter(
            module=module, transaction_type=transaction_type, active=True
        ).first()

    template_requirements = {}
    if template:
        template_requirements = {
            "fund": template.require_fund,
            "programme": template.require_programme,
            "project": template.require_project,
            "function": template.require_function,
            "economic": template.require_economic,
            "funding_source": template.require_funding_source,
            "location": template.require_location,
            "cost_centre": template.require_cost_centre,
            "counterparty": template.require_counterparty,
        }

    for field in DIMENSION_FIELDS:
        required = account_requirements.get(field, False) or template_requirements.get(field, False)
        if required and not dimensions.get(field):
            errors[field] = f"{field.replace('_',' ').title()} is required."

    if template:
        for rule in template.validation_rules.filter(active=True).select_related("account","dimension_value"):
            if rule.account_id and rule.account_id != account.pk:
                continue
            value = dimensions.get(rule.dimension_type)
            if rule.rule_type == "require" and not value:
                errors[rule.dimension_type] = rule.message or "Required classification is missing."
            elif rule.rule_type == "forbid" and value:
                errors[rule.dimension_type] = rule.message or "Classification is not permitted."
            elif rule.rule_type == "allow_value" and value and rule.dimension_value_id != value.pk:
                errors[rule.dimension_type] = rule.message or "Selected classification value is not permitted."
            elif rule.rule_type == "forbid_value" and value and rule.dimension_value_id == value.pk:
                errors[rule.dimension_type] = rule.message or "Selected classification value is forbidden."

    if errors:
        raise ValidationError(errors)

    return True
