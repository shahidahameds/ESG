from questionnaire.answer_extractor import (
    calculate_recycled_waste,
    build_total_recovered_record,
    normalize_report_text,
)


def test_recycled_waste_total():
    categories = {
        "Battery": 346.9,
        "E-waste": 705.0,
        "Hazardous waste": 24.1,
        "Non-hazardous waste": 3703.2,
        "Plastic waste": 179.2,
        "Construction and demolition": 450.3,
    }

    result = calculate_recycled_waste(categories)

    assert result["value"] == 5408.7
    assert result["unit"] == "MT"
    assert result["metric"] == "Waste recycled"


def test_total_recovered_includes_reuse():
    result = build_total_recovered_record(
        recycled_value=5408.7,
        reused_value=466.0,
    )

    assert result["value"] == 5874.7
    assert result["metric"] == "Total waste recovered"


def test_reused_waste_is_not_counted_as_recycled():
    categories = {
        "Battery": 346.9,
        "E-waste": 705.0,
        "Hazardous waste": 24.1,
        "Non-hazardous waste": 3703.2,
        "Plastic waste": 179.2,
        "Construction and demolition": 450.3,
    }

    result = calculate_recycled_waste(categories)

    assert result["value"] != 5874.7


def test_ocr_normalization():
    text = "FY 2Ϭ2ϱ"
    assert normalize_report_text(text) == "FY 2025"


def test_water_consumption_extraction():
    from questionnaire.answer_extractor import extract_water_consumption

    text = (
        "Water withdrawal, consumption and discharge in areas of water stress "
        "Total volume of water consumption (in kilolitres) "
        "878270 633900"

    )

    result = extract_water_consumption(text)

    assert result is not None
    assert result["value"] == 878270.0
    assert result["unit"] == "KL"
    assert result["reporting_period"] == "FY 2024-25"
    assert result["source_reference"] == "Page 158"
    assert result["review_status"] == "Needs Review"
    assert "water-stressed locations" in result["boundary"]


def test_water_extraction_returns_none_without_label():
    from questionnaire.answer_extractor import extract_water_consumption

    result = extract_water_consumption(
        "Total water withdrawal was 1201829 kilolitres"
    )

    assert result is None
