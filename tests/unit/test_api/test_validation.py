import re

import pytest

from api.validation import (
    RenderCostExceeded,
    validate_algorithm,
    validate_and_parse_parameters,
    validate_peak_options,
    validate_render_cost,
    validate_spectrum_peaks,
    validate_spectrum_text_range,
)

# Validate algorithm tests


def test_validate_algorithm_with_valid_algorithms():
    validate_algorithm("linear")
    validate_algorithm("inverse")
    validate_algorithm("modulo")


def test_validate_algorithm_with_none():
    try:
        validate_algorithm(None)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Unsupported algorithm" in str(e)


def test_validate_algorithm_with_invalid_algorithm():
    try:
        validate_algorithm("Bozo")
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Unsupported algorithm" in str(e)


def test_validate_algorithm_with_empty_string():
    try:
        validate_algorithm("")
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Unsupported algorithm" in str(e)


def test_validate_algorithm_case_sensitive():
    try:
        validate_algorithm("LINEAR")
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Unsupported algorithm" in str(e)


# Validate and parse parameters tests


def test_validate_and_parse_parameters_returns_defaults():
    data = {"compound": "caffeine"}

    result = validate_and_parse_parameters(data)

    assert result["compound"] == "caffeine"
    assert result["duration"] == 5
    assert result["sample_rate"] == 44100
    assert result["offset"] == 300
    assert result["scale"] == 100000
    assert result["shift"] == 1
    assert result["factor"] == 10
    assert result["modulus"] == 500
    assert result["base"] == 100
    assert result["hq"] is False


def test_validate_and_parse_parameters_with_explicit_values():
    data = {
        "compound": "caffeine",
        "offset": 500,
        "duration": 10.5,
        "sample_rate": 48000,
    }
    result = validate_and_parse_parameters(data)

    assert result["compound"] == "caffeine"
    assert result["offset"] == 500
    assert result["duration"] == 10.5
    assert result["sample_rate"] == 48000


def test_validate_and_parse_parameters_empty_data():
    data = {}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "No JSON data provided" == str(e)


def test_validate_and_parse_parameters_none_data():
    data = None
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "No JSON data provided" == str(e)


def test_validate_and_parse_parameters_list_data():
    data = [1, 2, 3]
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "No JSON data provided" == str(e)


def test_validate_and_parse_parameters_int_data():
    data = 123
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "No JSON data provided" == str(e)


def test_validate_and_parse_parameters_string_data():
    data = "caffeine"
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "No JSON data provided" == str(e)


def test_validate_and_parse_parameters_compound_whitespace():
    data = {"compound": "   "}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "No compound provided" == str(e)


def test_validate_and_parse_parameters_trims_compound():
    result = validate_and_parse_parameters({"compound": " \t citric acid \n "})

    assert result["compound"] == "citric acid"


def test_validate_and_parse_parameters_no_compound():
    data = {"compound": ""}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "No compound provided" == str(e)


def test_validate_and_parse_parameters_int_compound():
    data = {"compound": 123}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "compound must be a string" == str(e)


def test_validate_and_parse_parameters_list_compound():
    data = {"compound": ["caffeine"]}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "compound must be a string" == str(e)


def test_validate_and_parse_parameters_missing_compound_key():
    data = {"duration": 5}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "No compound provided" == str(e)


def test_validate_and_parse_parameters_compound_too_long():
    data = {
        "compound": "2-[(4R,5S,6S,7R,9R,11E,13E,15R,16R)-15-[[(2R,3R,4R,5R,6R)-3,4-dimethoxy-6-methyl-5-oxidanyl-oxan-2-yl]oxymethyl]-6-[(2R,3R,4R,5S,6R)-4-(dimethylamino)-5-[(2S,4R,5S,6S)-4,6-dimethyl-4,5-bis(oxidanyl)oxan-2-yl]oxy-6-methyl-3-oxidanyl-oxan-2-yl]oxy-16-ethyl-5,9,13-trimethyl-4-oxidanyl-2,10-bis(oxidanylidene)-1-oxacyclohexadeca-11,13-dien-7-yl]ethanall"
    }
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Compound name is too long. Maximum length is 349 characters." == str(e)


def test_validate_and_parse_parameters_counts_whitespace_in_compound_limit():
    data = {"compound": f" {'a' * 348} "}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Compound name is too long. Maximum length is 349 characters." == str(e)


# Invalid types


def test_validate_and_parse_parameters_invalid_sample_rate_float():
    data = {"compound": "Caffeine", "sample_rate": "5000.1"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Invalid sample_rate. Must be an integer." == str(e)


def test_validate_and_parse_parameters_invalid_offset():
    data = {"compound": "Caffeine", "offset": "Not a number"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Invalid offset. Must be a float." == str(e)


def test_validate_and_parse_parameters_invalid_scale():
    data = {"compound": "Caffeine", "scale": "Not a number"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Invalid scale. Must be a float." == str(e)


def test_validate_and_parse_parameters_invalid_shift():
    data = {"compound": "Caffeine", "shift": "Not a number"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Invalid shift. Must be a float." == str(e)


def test_validate_and_parse_parameters_invalid_duration():
    data = {"compound": "Caffeine", "duration": "Not a number"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Invalid duration. Must be a float." == str(e)


def test_validate_and_parse_parameters_invalid_factor():
    data = {"compound": "Caffeine", "factor": "Not a number"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Invalid factor. Must be a float." == str(e)


def test_validate_and_parse_parameters_invalid_modulus():
    data = {"compound": "Caffeine", "modulus": "Not a number"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Invalid modulus. Must be a float." == str(e)


def test_validate_and_parse_parameters_invalid_base():
    data = {"compound": "Caffeine", "base": "Not a number"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Invalid base. Must be a float." == str(e)


def test_validate_and_parse_parameters_hq_true():
    data = {"compound": "caffeine", "hq": True}
    result = validate_and_parse_parameters(data)
    assert result["hq"] is True


def test_validate_and_parse_parameters_hq_false():
    data = {"compound": "caffeine", "hq": False}
    result = validate_and_parse_parameters(data)
    assert result["hq"] is False


@pytest.mark.parametrize(
    ("param", "message"),
    [
        ("offset", "Invalid offset. Must be a float."),
        ("scale", "Invalid scale. Must be a float."),
        ("shift", "Invalid shift. Must be a float."),
        ("duration", "Invalid duration. Must be a float."),
        ("factor", "Invalid factor. Must be a float."),
        ("modulus", "Invalid modulus. Must be a float."),
        ("base", "Invalid base. Must be a float."),
        ("sample_rate", "Invalid sample_rate. Must be an integer."),
    ],
)
@pytest.mark.parametrize("value", [True, False])
def test_validate_and_parse_parameters_rejects_bool_numbers(param, message, value):
    with pytest.raises(ValueError, match=f"^{re.escape(message)}$"):
        validate_and_parse_parameters({"compound": "caffeine", param: value})


def test_validate_and_parse_parameters_rejects_int_too_large_for_float():
    with pytest.raises(ValueError, match=r"^Invalid offset\. Must be a float\.$"):
        validate_and_parse_parameters({"compound": "caffeine", "offset": 10**400})


def test_validate_and_parse_parameters_invalid_hq_string():
    data = {"compound": "caffeine", "hq": "true"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Invalid hq. Must be a boolean." == str(e)


def test_validate_and_parse_parameters_invalid_hq_int():
    data = {"compound": "caffeine", "hq": 1}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Invalid hq. Must be a boolean." == str(e)


def test_validate_and_parse_parameters_invalid_sample_rate_not_a_number():
    data = {"compound": "Caffeine", "sample_rate": "Not a number"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Invalid sample_rate. Must be an integer." == str(e)


# Range tests


def test_validate_and_parse_parameters_offset_too_low():
    data = {"compound": "Caffeine", "offset": "-1000001"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "must be between -1,000,000 and 1,000,000." in str(e)


def test_validate_and_parse_parameters_offset_too_high():
    data = {"compound": "Caffeine", "offset": "1000001"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "must be between -1,000,000 and 1,000,000." in str(e)


def test_validate_and_parse_parameters_scale_too_low():
    data = {"compound": "Caffeine", "scale": "-1000001"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "must be between -1,000,000 and 1,000,000." in str(e)


def test_validate_and_parse_parameters_scale_too_high():
    data = {"compound": "Caffeine", "scale": "1000001"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "must be between -1,000,000 and 1,000,000." in str(e)


def test_validate_and_parse_parameters_shift_too_low():
    data = {"compound": "Caffeine", "shift": "-1000001"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "must be between -1,000,000 and 1,000,000." in str(e)


def test_validate_and_parse_parameters_shift_too_high():
    data = {"compound": "Caffeine", "shift": "1000001"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "must be between -1,000,000 and 1,000,000." in str(e)


def test_validate_and_parse_parameters_factor_too_low():
    data = {"compound": "Caffeine", "factor": "-1000001"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "must be between -1,000,000 and 1,000,000." in str(e)


def test_validate_and_parse_parameters_factor_too_high():
    data = {"compound": "Caffeine", "factor": "1000001"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "must be between -1,000,000 and 1,000,000." in str(e)


def test_validate_and_parse_parameters_modulus_too_low():
    data = {"compound": "Caffeine", "modulus": "-1000001"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "must be between -1,000,000 and 1,000,000." in str(e)


def test_validate_and_parse_parameters_modulus_too_high():
    data = {"compound": "Caffeine", "modulus": "1000001"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "must be between -1,000,000 and 1,000,000." in str(e)


def test_validate_and_parse_parameters_base_too_low():
    data = {"compound": "Caffeine", "base": "-1000001"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "must be between -1,000,000 and 1,000,000." in str(e)


def test_validate_and_parse_parameters_base_too_high():
    data = {"compound": "Caffeine", "base": "1000001"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "must be between -1,000,000 and 1,000,000." in str(e)


def test_validate_and_parse_parameters_duration_too_low():
    data = {"compound": "Caffeine", "duration": "0"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Duration must be between 0.01 and 30 seconds." == str(e)


def test_validate_and_parse_parameters_duration_too_high():
    data = {"compound": "Caffeine", "duration": "31"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Duration must be between 0.01 and 30 seconds." == str(e)


def test_validate_and_parse_parameters_sample_rate_too_low():
    data = {"compound": "Caffeine", "sample_rate": "3499"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Sample rate must be between 3500 and 192000." == str(e)


def test_validate_and_parse_parameters_sample_rate_too_high():
    data = {"compound": "Caffeine", "sample_rate": "192001"}
    try:
        validate_and_parse_parameters(data)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Sample rate must be between 3500 and 192000." == str(e)


# Custom compound validation tests


def test_validate_spectrum_text_range_valid():
    validate_spectrum_text_range("1 2")
    validate_spectrum_text_range("73.04018778 16.07433749")
    validate_spectrum_text_range("1" * 100000)


def test_validate_spectrum_text_range_too_short():
    try:
        validate_spectrum_text_range("12")
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Spectrum data must be between 3 and 100,000 characters." == str(e)


def test_validate_spectrum_text_range_too_long():
    try:
        validate_spectrum_text_range("1" * 100001)
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Spectrum data must be between 3 and 100,000 characters." == str(e)


# Validate spectrum peaks tests


def test_validate_spectrum_peaks_empty():
    try:
        validate_spectrum_peaks([])
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Spectrum data contains no peaks" == str(e)


@pytest.mark.parametrize(
    "peak",
    [
        pytest.param((float("nan"), 100.0), id="nan-mz"),
        pytest.param((float("inf"), 100.0), id="positive-infinite-mz"),
        pytest.param((float("-inf"), 100.0), id="negative-infinite-mz"),
        pytest.param((50.0, float("nan")), id="nan-intensity"),
        pytest.param((50.0, float("inf")), id="positive-infinite-intensity"),
        pytest.param((50.0, float("-inf")), id="negative-infinite-intensity"),
    ],
)
def test_validate_spectrum_peaks_rejects_non_finite_values(
    peak: tuple[float, float],
):
    with pytest.raises(ValueError, match="must be finite"):
        validate_spectrum_peaks([peak])


def test_validate_spectrum_peaks_reports_first_offender():
    try:
        validate_spectrum_peaks([(50.0, 100.0), (80.0, 0.0), (90.0, -9.0)])
        raise AssertionError("Expected ValueError to be raised")
    except ValueError as e:
        assert "Peak intensities must be greater than 0" in str(e)
        assert "80" in str(e)
        assert "90" not in str(e)


# Validate render cost tests


def _cost_spectrum(n: int) -> list[tuple[float, float]]:
    return [(100.0, 1.0)] * n


def test_validate_render_cost_under_budget_passes():
    validate_render_cost(_cost_spectrum(100), duration=5, sample_rate=44100, hq=False)


def test_validate_render_cost_at_budget_passes():
    validate_render_cost(
        _cost_spectrum(5000), duration=5.0, sample_rate=100000, hq=False
    )


def test_validate_render_cost_over_budget_raises():
    try:
        validate_render_cost(
            _cost_spectrum(5001), duration=5.0, sample_rate=100000, hq=False
        )
        raise AssertionError("Expected RenderCostExceeded to be raised")
    except RenderCostExceeded as e:
        assert "too large" in str(e)
        assert "duration or sample rate" in str(e)


def test_validate_render_cost_hq_factor_tips_over_budget():
    validate_render_cost(_cost_spectrum(900), duration=5.0, sample_rate=100000, hq=True)
    validate_render_cost(
        _cost_spectrum(1200), duration=5.0, sample_rate=100000, hq=False
    )
    try:
        validate_render_cost(
            _cost_spectrum(1200), duration=5.0, sample_rate=100000, hq=True
        )
        raise AssertionError("Expected RenderCostExceeded to be raised")
    except RenderCostExceeded:
        pass


def test_render_cost_exceeded_is_value_error():
    assert issubclass(RenderCostExceeded, ValueError)


# Validate peak options tests


def test_validate_peak_options_defaults_to_none():
    assert validate_peak_options({}) == {
        "min_peaks": None,
        "max_peaks": None,
        "top_peaks": None,
    }


def test_validate_peak_options_allows_equal_range_and_smaller_top_peaks():
    args = {"min_peaks": "12", "max_peaks": "12", "top_peaks": "1"}

    assert validate_peak_options(args) == {
        "min_peaks": 12,
        "max_peaks": 12,
        "top_peaks": 1,
    }


@pytest.mark.parametrize("name", ["min_peaks", "max_peaks", "top_peaks"])
@pytest.mark.parametrize("value", ["", "0", "-1", "+5", "1.5", "1_0", " 5", "abc", "²"])
def test_validate_peak_options_rejects_invalid_numbers(name, value):
    with pytest.raises(ValueError, match=f"{name} must be a positive integer."):
        validate_peak_options({name: value})


def test_validate_peak_options_rejects_reversed_range():
    with pytest.raises(ValueError, match="min_peaks cannot be greater than max_peaks"):
        validate_peak_options({"min_peaks": "10", "max_peaks": "9"})
