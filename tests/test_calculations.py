
import pytest

from calculations.emissions import (
    calculate_emissions,
    calculate_total_emissions,
)


def test_scope_2_calculation():
    result = calculate_emissions(
        activity_value=1000,
        activity_unit="kWh",
        emission_factor=0.5,
        factor_unit="kgCO2e/kWh",
        scope="Scope 2",
        source_reference="Test factor source",
    )

    assert result["emissions_kgco2e"] == 500
    assert result["emissions_tco2e"] == 0.5


def test_negative_activity_rejected():
    with pytest.raises(ValueError):
        calculate_emissions(
            activity_value=-100,
            activity_unit="kWh",
            emission_factor=0.5,
            factor_unit="kgCO2e/kWh",
            scope="Scope 2",
            source_reference="Test source",
        )


def test_unit_mismatch_rejected():
    with pytest.raises(ValueError):
        calculate_emissions(
            activity_value=100,
            activity_unit="kWh",
            emission_factor=0.5,
            factor_unit="kgCO2e/litre",
            scope="Scope 2",
            source_reference="Test source",
        )


def test_total_emissions():
    calculations = [
        {
            "scope": "Scope 1",
            "emissions_kgco2e": 1000,
        },
        {
            "scope": "Scope 2",
            "emissions_kgco2e": 2000,
        },
        {
            "scope": "Scope 3",
            "emissions_kgco2e": 3000,
        },
    ]

    result = calculate_total_emissions(calculations)

    assert result["total_kgco2e"] == 6000
    assert result["total_tco2e"] == 6
