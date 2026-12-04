import pytest

from api import routes
from app import app, limiter
from db import get_db_cursor


@pytest.fixture
def client(monkeypatch):
    """Create test client"""
    app.config["TESTING"] = True
    monkeypatch.setattr(limiter, "enabled", False)
    return app.test_client()


# massbank tests


def test_generate_audio_with_linear_algorithm(client):
    """Test linear algorithm endpoint with local database"""
    response = client.post(
        "/massbank/linear",
        json={
            "compound": "caffeine",
            "offset": 400,
            "duration": 3,
            "sample_rate": 48000,
        },
        content_type="application/json",
    )

    assert response.status_code == 200
    data = response.get_json()

    assert "audio_base64" in data
    assert "compound" in data
    assert "caffeine" in data["compound"].lower()
    assert data["algorithm"] == "linear"
    assert "parameters" in data
    assert data["parameters"]["offset"] == 400
    assert "audio_settings" in data
    assert data["audio_settings"]["duration"] == 3
    assert data["audio_settings"]["sample_rate"] == 48000
    assert data["audio_settings"]["hq"] is False
    assert "spectrum" in data
    assert len(data["spectrum"]) > 0


def test_generate_audio_hq_mode(client):
    """hq=true is echoed in audio_settings."""
    response = client.post(
        "/massbank/linear",
        json={"compound": "caffeine", "duration": 1, "hq": True},
        content_type="application/json",
    )

    assert response.status_code == 200
    data = response.get_json()
    assert data["audio_settings"]["hq"] is True


def test_generate_audio_invalid_hq(client):
    """Non-boolean hq is rejected."""
    response = client.post(
        "/massbank/linear",
        json={"compound": "caffeine", "hq": "true"},
        content_type="application/json",
    )

    assert response.status_code == 400
    data = response.get_json()
    assert "Invalid hq" in data["error"]


def test_generate_audio_with_inverse_algorithm(client):
    """Test inverse algorithm endpoint with local database"""
    response = client.post(
        "/massbank/inverse",
        json={"compound": "biotin", "scale": 2, "shift": 100},
        content_type="application/json",
    )

    assert response.status_code == 200
    data = response.get_json()

    assert "audio_base64" in data
    assert "compound" in data
    assert "biotin" in data["compound"].lower()
    assert data["algorithm"] == "inverse"
    assert "parameters" in data
    assert data["parameters"]["scale"] == 2
    assert data["parameters"]["shift"] == 100
    assert "spectrum" in data
    assert len(data["spectrum"]) > 0


def test_generate_audio_with_modulo_algorithm(client):
    """Test modulo algorithm endpoint with local database"""
    response = client.post(
        "/massbank/modulo",
        json={
            "compound": "folate",
            "factor": 15,
            "modulus": 600,
            "base": 150,
        },
        content_type="application/json",
    )

    assert response.status_code == 200
    data = response.get_json()

    assert "audio_base64" in data
    assert "compound" in data
    assert "folate" in data["compound"].lower()
    assert data["algorithm"] == "modulo"
    assert "parameters" in data
    assert data["parameters"]["factor"] == 15
    assert data["parameters"]["modulus"] == 600
    assert data["parameters"]["base"] == 150
    assert "spectrum" in data
    assert len(data["spectrum"]) > 0


def test_generate_audio_with_nonexistent_compound(client):
    """Test error handling for compound not found in database"""
    response = client.post(
        "/massbank/linear",
        json={"compound": "nonexistentcompound12345"},
        content_type="application/json",
    )

    assert response.status_code == 404
    data = response.get_json()

    assert "error" in data
    assert "No records found" in data["error"]


def test_popular_endpoint_returns_success(client):
    response = client.get("/popular")
    assert response.status_code == 200

    data = response.get_json()
    assert "popular" in data
    assert isinstance(data["popular"], list)

    if len(data["popular"]) > 0:
        assert "compound" in data["popular"][0]
        assert "search_count" in data["popular"][0]
        assert isinstance(data["popular"][0]["search_count"], int)


def test_history_endpoint_returns_success(client):
    response = client.get("/history")
    assert response.status_code == 200

    data = response.get_json()
    assert "history" in data
    assert isinstance(data["history"], list)

    if len(data["history"]) > 0:
        assert "compound" in data["history"][0]
        assert "accession" in data["history"][0]
        assert "created_at" in data["history"][0]


@pytest.mark.parametrize(
    ("endpoint", "query_name", "limit", "expected"),
    [
        ("/history", "get_search_history", None, 20),
        ("/history", "get_search_history", "500", 100),
        ("/history", "get_search_history", "0", 1),
        ("/history", "get_search_history", "-5", 1),
        ("/history", "get_search_history", "abc", 20),
        ("/popular", "get_popular_compounds", None, 20),
        ("/popular", "get_popular_compounds", "500", 100),
        ("/popular", "get_popular_compounds", "0", 1),
    ],
)
def test_read_endpoints_clamp_limit(
    client, monkeypatch, endpoint, query_name, limit, expected
):
    received = []

    def fake_query(limit):
        received.append(limit)
        return []

    monkeypatch.setattr(routes, query_name, fake_query)

    query = {} if limit is None else {"limit": limit}
    response = client.get(endpoint, query_string=query)

    assert response.status_code == 200
    assert received == [expected]


# Custom tests


def test_custom_linear_endpoint_success(client):
    response = client.post(
        "/custom/linear",
        json={
            "spectrum_text": "73.04018778 16.07433749\n75.05583784 2.042927662",
            "offset": 200,
            "duration": 3,
            "sample_rate": 44100,
        },
        content_type="application/json",
    )

    assert response.status_code == 200
    data = response.get_json()

    assert "audio_base64" in data
    assert data["compound"] == "Custom Compound"
    assert data["accession"] == "CUSTOM-001"
    assert "spectrum" in data
    assert len(data["spectrum"]) == 2


def test_custom_endpoint_missing_spectrum_text(client):
    response = client.post(
        "/custom/linear",
        json={"duration": 3, "sample_rate": 44100},
        content_type="application/json",
    )

    assert response.status_code == 400
    data = response.get_json()
    assert data["error"] == "spectrum_text is required"


def test_custom_endpoint_spectrum_too_short(client):
    response = client.post(
        "/custom/linear",
        json={"spectrum_text": "12"},
        content_type="application/json",
    )

    assert response.status_code == 400
    data = response.get_json()
    assert data["error"] == "Spectrum data must be between 3 and 100,000 characters."


def test_custom_endpoint_spectrum_too_long(client):
    response = client.post(
        "/custom/linear",
        json={"spectrum_text": "1" * 100001},
        content_type="application/json",
    )
    assert response.status_code == 400
    data = response.get_json()
    assert data["error"] == "Spectrum data must be between 3 and 100,000 characters."


def test_custom_endpoint_invalid_spectrum(client):
    response = client.post(
        "/custom/linear",
        json={"spectrum_text": "not numbers at all"},
        content_type="application/json",
    )

    assert response.status_code == 400
    data = response.get_json()
    assert "Invalid spectrum data format" in data["error"]


def test_custom_endpoint_body_exceeds_max_content_length(client):
    huge = "1 " * 150_000  # ~300 KB body, over the 200 KB cap
    response = client.post(
        "/custom/linear",
        json={"spectrum_text": huge},
        content_type="application/json",
    )

    assert response.status_code == 413
    data = response.get_json()
    assert data["error"] == "Request body too large"


def test_custom_endpoint_non_positive_intensity(client):
    response = client.post(
        "/custom/linear",
        json={"spectrum_text": "50 0\n80 100"},
        content_type="application/json",
    )

    assert response.status_code == 400
    data = response.get_json()
    assert "Peak intensities must be greater than 0" in data["error"]


def test_custom_endpoint_non_finite_frequency(client):
    response = client.post(
        "/custom/modulo",
        json={"spectrum_text": "1e308 1", "duration": 0.01, "sample_rate": 3500},
        content_type="application/json",
    )

    assert response.status_code == 400
    data = response.get_json()
    assert "non-finite frequency" in data["error"]


@pytest.mark.parametrize(
    ("algorithm", "params", "message"),
    [
        ("inverse", {"shift": -50}, "produces division by zero"),
        ("modulo", {"modulus": 0}, "Modulus cannot be zero."),
    ],
)
def test_custom_endpoint_algorithm_errors(client, algorithm, params, message):
    response = client.post(
        f"/custom/{algorithm}",
        json={"spectrum_text": "50 10\n80 100", **params},
        content_type="application/json",
    )

    assert response.status_code == 400
    assert message in response.get_json()["error"]


def test_custom_endpoint_all_zero_intensity(client):
    response = client.post(
        "/custom/linear",
        json={"spectrum_text": "50 0\n80 0"},
        content_type="application/json",
    )

    assert response.status_code == 400
    data = response.get_json()
    assert "Peak intensities must be greater than 0" in data["error"]


def test_custom_endpoint_whitespace_only_spectrum(client):
    response = client.post(
        "/custom/linear",
        json={"spectrum_text": "   "},
        content_type="application/json",
    )

    assert response.status_code == 400
    data = response.get_json()
    assert data["error"] == "Spectrum data contains no peaks"


# Render cost guard tests


def test_massbank_rejects_oversized_render(client):
    response = client.post(
        "/massbank/linear",
        json={"compound": "Cyclopyrroxanthin", "duration": 30, "sample_rate": 192000},
        content_type="application/json",
    )

    assert response.status_code == 422
    data = response.get_json()
    assert "too large" in data["error"]


def test_custom_rejects_oversized_render(client):
    spectrum_text = "\n".join("100.0 1.0" for _ in range(300))
    response = client.post(
        "/custom/linear",
        json={
            "spectrum_text": spectrum_text,
            "duration": 30,
            "sample_rate": 192000,
            "hq": True,
        },
        content_type="application/json",
    )

    assert response.status_code == 422
    data = response.get_json()
    assert "too large" in data["error"]


# Malformed body tests


def test_massbank_rejects_non_object_body(client):
    response = client.post(
        "/massbank/linear",
        json=[1, 2, 3],
        content_type="application/json",
    )

    assert response.status_code == 400
    data = response.get_json()
    assert data["error"] == "No JSON data provided"


def test_custom_rejects_non_object_body(client):
    response = client.post(
        "/custom/linear",
        json=123,
        content_type="application/json",
    )

    assert response.status_code == 400
    data = response.get_json()
    assert data["error"] == "spectrum_text is required"


def test_massbank_rejects_non_string_compound(client):
    response = client.post(
        "/massbank/linear",
        json={"compound": 123},
        content_type="application/json",
    )

    assert response.status_code == 400
    data = response.get_json()
    assert data["error"] == "compound must be a string"


def test_custom_rejects_non_string_spectrum_text(client):
    response = client.post(
        "/custom/linear",
        json={"spectrum_text": 123},
        content_type="application/json",
    )

    assert response.status_code == 400
    data = response.get_json()
    assert data["error"] == "spectrum_text must be a string"


# random tests


@pytest.mark.parametrize("algorithm", ["linear", "inverse", "modulo"])
def test_random_matches_massbank(client, algorithm):
    response = client.get(f"/random?algorithm={algorithm}&max_peaks=500")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"

    data = response.get_json()
    assert data["peak_count"] == len(data["spectrum"])

    generated = client.post(
        f"/massbank/{algorithm}", json={"compound": data["compound"], "duration": 0.01}
    ).get_json()

    for key in ("compound", "accession", "algorithm", "parameters"):
        assert data[key] == generated[key]

    def by_mz_and_intensity(peak):
        return peak["mz"], peak["intensity"]

    assert sorted(data["spectrum"], key=by_mz_and_intensity) == sorted(
        generated["spectrum"], key=by_mz_and_intensity
    )


def test_random_defaults_to_linear(client):
    data = client.get("/random").get_json()

    assert data["algorithm"] == "linear"
    assert data["parameters"] == {"offset": 300.0}


def test_random_top_peaks_trims_after_picking(client):
    data = client.get("/random?min_peaks=12&top_peaks=12").get_json()

    assert data["peak_count"] >= 12
    assert len(data["spectrum"]) == 12
    assert max(peak["amplitude_linear"] for peak in data["spectrum"]) == 1
    mz_values = [peak["mz"] for peak in data["spectrum"]]
    assert mz_values == sorted(mz_values)


def test_random_has_no_side_effects(client, monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("/random must not log, notify or render")

    for name in (
        "log_search",
        "notify_audio_generated_async",
        "notify_station_async",
        "generate_combined_wav_bytes_and_data",
    ):
        monkeypatch.setattr(routes, name, fail)

    def history_rows():
        with get_db_cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM search_history")
            return cursor.fetchone()[0]

    before = history_rows()
    assert client.get("/random").status_code == 200
    assert history_rows() == before


@pytest.mark.parametrize(
    ("query", "error"),
    [
        ("algorithm=fourier", "Unsupported algorithm"),
        ("min_peaks=abc", "min_peaks must be a positive integer."),
        ("top_peaks=0", "top_peaks must be a positive integer."),
        ("min_peaks=10&max_peaks=9", "min_peaks cannot be greater than max_peaks."),
    ],
)
def test_random_rejects_invalid_options(client, query, error):
    response = client.get(f"/random?{query}")

    assert response.status_code == 400
    assert response.headers["Cache-Control"] == "no-store"
    assert error in response.get_json()["error"]


def test_random_without_a_match_returns_404(client):
    response = client.get("/random?min_peaks=352&max_peaks=352")

    assert response.status_code == 404
    assert response.headers["Cache-Control"] == "no-store"
    assert response.get_json() == {"error": "No compound matches these filters"}


def test_random_allows_cross_origin_requests(client):
    response = client.get(
        "/random?min_peaks=abc", headers={"Origin": "https://example.com"}
    )

    assert response.headers["Access-Control-Allow-Origin"] == "https://example.com"
