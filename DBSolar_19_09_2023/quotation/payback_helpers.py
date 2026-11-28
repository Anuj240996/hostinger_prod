"""Shared payback / subsidy math for CRM detail and quotation PDFs."""

RESIDENTIAL_SUBSIDY_AMOUNT = 78000.0


def is_residential_consumer(quotation):
    ctype = (getattr(quotation, "consumer_type", None) or "Residential").strip().lower()
    return ctype == "residential"


def quotation_subsidy_amount(quotation):
    """MNRE-style subsidy applies to Residential only."""
    if is_residential_consumer(quotation):
        return float(RESIDENTIAL_SUBSIDY_AMOUNT)
    return 0.0


def build_payback_context(quotation, unit_rate=None):
    """
    Payback table inputs used by CRM Financial analysis and PDF payback sections.
    Non-residential: subsidy is 0; after-subsidy and payback use full investment.
    """
    plant_capacity = (
        float(quotation.plant_capacity_kw.capacity) if quotation.plant_capacity_kw else 0.0
    )
    if unit_rate is None:
        unit_rate = float(quotation.electricity_unit_rate or 11.00)
    else:
        unit_rate = float(unit_rate)

    subsidy = quotation_subsidy_amount(quotation)
    show_subsidy = is_residential_consumer(quotation)
    investment_cost = float(quotation.final_amount or quotation.net_amount or 0)
    units_generated_per_year = plant_capacity * 4 * 365
    yearly_saving = units_generated_per_year * unit_rate
    after_subsidy_amount = investment_cost - subsidy
    payback_period = (
        round(after_subsidy_amount / yearly_saving, 1) if yearly_saving > 0 else 0
    )
    return {
        "plant_capacity_kw": plant_capacity,
        "units_generated_per_year": units_generated_per_year,
        "unit_rate": unit_rate,
        "yearly_saving": yearly_saving,
        "investment_cost": investment_cost,
        "subsidy_amount": subsidy,
        "after_subsidy_amount": after_subsidy_amount,
        "payback_period": payback_period,
        "show_subsidy": show_subsidy,
    }
