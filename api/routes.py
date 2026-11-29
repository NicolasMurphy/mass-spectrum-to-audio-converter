import base64
from typing import Any

from flask import request

from audio import (
    generate_combined_wav_bytes_and_data,
    parse_spectrum_text,
    strongest_peaks,
    transform_spectrum,
)
from db import (
    get_massbank_peaks,
    get_popular_compounds,
    get_random_compound_name,
    get_search_history,
    log_search,
)
from utils import notify_audio_generated_async, notify_station_async

from .validation import (
    AudioParametersBase,
    RenderCostExceeded,
    validate_algorithm,
    validate_and_parse_parameters,
    validate_peak_options,
    validate_render_cost,
    validate_spectrum_peaks,
    validate_spectrum_text_range,
)

DEFAULT_ALGORITHM_PARAMETERS: dict[str, dict[str, float]] = {
    "linear": {"offset": 300.0},
    "inverse": {"scale": 100000.0, "shift": 1.0},
    "modulo": {"factor": 10.0, "modulus": 500.0, "base": 100.0},
}
NO_STORE = {"Cache-Control": "no-store"}


def _algorithm_parameters(
    algorithm: str, params: AudioParametersBase
) -> dict[str, float]:
    if algorithm == "linear":
        return {"offset": params["offset"]}
    if algorithm == "inverse":
        return {"scale": params["scale"], "shift": params["shift"]}
    if algorithm == "modulo":
        return {
            "factor": params["factor"],
            "modulus": params["modulus"],
            "base": params["base"],
        }
    return {}


def history() -> tuple[dict[str, Any], int]:
    limit = request.args.get("limit", default=20, type=int)
    limit = max(1, min(limit, 100))
    history_data = get_search_history(limit=limit)
    return {"history": history_data}, 200


def popular() -> tuple[dict[str, Any], int]:
    limit = request.args.get("limit", default=20, type=int)
    limit = max(1, min(limit, 100))
    popular_data = get_popular_compounds(limit=limit)
    return {"popular": popular_data}, 200


def random_compound() -> tuple[dict[str, Any], int, dict[str, str]]:
    algorithm = request.args.get("algorithm", "linear")

    try:
        validate_algorithm(algorithm)
        options = validate_peak_options(request.args)
    except ValueError as e:
        return {"error": str(e)}, 400, NO_STORE

    name = get_random_compound_name(options["min_peaks"], options["max_peaks"])
    if name is None:
        return {"error": "No compound matches these filters"}, 404, NO_STORE

    compound_data = get_massbank_peaks(name)
    parameters = DEFAULT_ALGORITHM_PARAMETERS[algorithm]
    peaks = transform_spectrum(
        compound_data["spectrum"], algorithm=algorithm, **parameters
    )
    peak_count = len(peaks)
    if options["top_peaks"] is not None:
        peaks = strongest_peaks(peaks, options["top_peaks"])

    response_data: dict[str, Any] = {
        "compound": compound_data["compound_name"],
        "accession": compound_data["accession"],
        "algorithm": algorithm,
        "parameters": parameters,
        "peak_count": peak_count,
        "spectrum": peaks,
    }
    return response_data, 200, NO_STORE


def generate_audio_with_data(algorithm: str) -> tuple[dict[str, Any], int]:
    try:
        validate_algorithm(algorithm)
    except ValueError as e:
        return {"error": str(e)}, 400

    data: dict[str, Any] | None = request.get_json()

    try:
        params = validate_and_parse_parameters(data)
    except ValueError as e:
        return {"error": str(e)}, 400

    try:
        compound_data = get_massbank_peaks(params["compound"])

        validate_render_cost(
            compound_data["spectrum"],
            duration=params["duration"],
            sample_rate=params["sample_rate"],
            hq=params["hq"],
        )

        wav_buffer, transformed_data = generate_combined_wav_bytes_and_data(
            compound_data["spectrum"],
            algorithm=algorithm,
            offset=params["offset"],
            scale=params["scale"],
            shift=params["shift"],
            factor=params["factor"],
            modulus=params["modulus"],
            base=params["base"],
            duration=params["duration"],
            sample_rate=params["sample_rate"],
            hq=params["hq"],
        )
        audio_base64 = base64.b64encode(wav_buffer.getvalue()).decode()

        log_search(compound_data["compound_name"], compound_data["accession"])

        notify_audio_generated_async(
            compound_data["compound_name"],
            compound_data["accession"],
            algorithm,
            params["duration"],
            params["sample_rate"],
        )

        notify_station_async(
            compound_data["compound_name"],
            compound_data["accession"],
            algorithm,
            _algorithm_parameters(algorithm, params),
            transformed_data,
        )

        response_data: dict[str, Any] = {
            "compound": compound_data["compound_name"],
            "accession": compound_data["accession"],
            "audio_base64": audio_base64,
            "spectrum": transformed_data,
            "algorithm": algorithm,
            "parameters": _algorithm_parameters(algorithm, params),
            "audio_settings": {
                "duration": params["duration"],
                "sample_rate": params["sample_rate"],
                "hq": params["hq"],
            },
        }

        return response_data, 200

    except RenderCostExceeded as e:
        return {"error": str(e)}, 422
    except ValueError as e:
        error_msg = str(e)
        if "No records found" in error_msg:
            return {"error": error_msg}, 404
        return {"error": error_msg}, 400


def generate_audio_with_custom_data(algorithm: str) -> tuple[dict[str, Any], int]:
    try:
        validate_algorithm(algorithm)
    except ValueError as e:
        return {"error": str(e)}, 400

    data: dict[str, Any] | None = request.get_json()

    if not isinstance(data, dict) or "spectrum_text" not in data:
        return {"error": "spectrum_text is required"}, 400

    spectrum_text = data["spectrum_text"]
    if not isinstance(spectrum_text, str):
        return {"error": "spectrum_text must be a string"}, 400

    try:
        validate_spectrum_text_range(spectrum_text)
    except ValueError as e:
        return {"error": str(e)}, 400

    try:
        params = validate_and_parse_parameters(data, require_compound=False)
    except ValueError as e:
        return {"error": str(e)}, 400

    try:
        spectrum = parse_spectrum_text(data["spectrum_text"])
        validate_spectrum_peaks(spectrum)

        validate_render_cost(
            spectrum,
            duration=params["duration"],
            sample_rate=params["sample_rate"],
            hq=params["hq"],
        )

        wav_buffer, transformed_data = generate_combined_wav_bytes_and_data(
            spectrum,
            algorithm=algorithm,
            offset=params["offset"],
            scale=params["scale"],
            shift=params["shift"],
            factor=params["factor"],
            modulus=params["modulus"],
            base=params["base"],
            duration=params["duration"],
            sample_rate=params["sample_rate"],
            hq=params["hq"],
        )
        audio_base64 = base64.b64encode(wav_buffer.getvalue()).decode()

        compound_name = "Custom Compound"
        accession = "CUSTOM-001"

        notify_station_async(
            compound_name,
            accession,
            algorithm,
            _algorithm_parameters(algorithm, params),
            transformed_data,
        )

        response_data: dict[str, Any] = {
            "compound": compound_name,
            "accession": accession,
            "audio_base64": audio_base64,
            "spectrum": transformed_data,
            "algorithm": algorithm,
            "parameters": _algorithm_parameters(algorithm, params),
            "audio_settings": {
                "duration": params["duration"],
                "sample_rate": params["sample_rate"],
                "hq": params["hq"],
            },
        }

        return response_data, 200

    except RenderCostExceeded as e:
        return {"error": str(e)}, 422
    except ValueError as e:
        return {"error": str(e)}, 400
