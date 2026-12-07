
from typing import Any


VALID_SCOPES = {"Scope 1", "Scope 2", "Scope 3"}


def calculate_emissions(
    activity_value: float,
    activity_unit: str,
    emission_factor: float,
    factor_unit: str,
    scope: str,
    source_reference: str,
) -> dict[str, Any]:
    """
    Calculate emissions deterministically.

    factor_unit must be expressed as:
    kgCO2e per activity unit.

    Example:
    Activity = 1000 kWh
    Factor = 0.5 kgCO2e/kWh
    Result = 500 kgCO2e
    """

    if scope not in VALID_SCOPES:
        raise ValueError(f"Invalid emissions scope: {scope}")

    if activity_value < 0:
        raise ValueError("Activity value cannot be negative")

    if emission_factor < 0:
        raise ValueError("Emission factor cannot be negative")

    if not activity_unit.strip():
        raise ValueError("Activity unit is required")

    if not source_reference.strip():
        raise ValueError("Source reference is required")

    expected_factor_unit = f"kgCO2e/{activity_unit}"

    if factor_unit != expected_factor_unit:
        raise ValueError(
            f"Unit mismatch. Expected '{expected_factor_unit}', "
            f"received '{factor_unit}'. Convert units explicitly first."
        )

    emissions_kg = activity_value * emission_factor

    return {
        "scope": scope,
        "activity_value": activity_value,
        "activity_unit": activity_unit,
        "emission_factor": emission_factor,
        "factor_unit": factor_unit,
        "emissions_kgco2e": round(emissions_kg, 6),
        "emissions_tco2e": round(emissions_kg / 1000, 6),
        "source_reference": source_reference,
        "calculation_method": "activity_data × emission_factor",
    }


def calculate_total_emissions(
    calculations: list[dict[str, Any]]
) -> dict[str, Any]:
    """Aggregate calculated emissions by scope and overall."""

    totals = {
        "Scope 1": 0.0,
        "Scope 2": 0.0,
        "Scope 3": 0.0,
    }

    for item in calculations:
        scope = item["scope"]

        if scope not in totals:
            raise ValueError(f"Invalid emissions scope: {scope}")

        totals[scope] += item["emissions_kgco2e"]

    total_kg = sum(totals.values())

    return {
        "scope_totals_kgco2e": {
            scope: round(value, 6)
            for scope, value in totals.items()
        },
        "scope_totals_tco2e": {
            scope: round(value / 1000, 6)
            for scope, value in totals.items()
        },
        "total_kgco2e": round(total_kg, 6),
        "total_tco2e": round(total_kg / 1000, 6),
    }
