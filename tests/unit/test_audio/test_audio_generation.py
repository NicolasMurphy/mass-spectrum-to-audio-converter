import numpy as np
import pytest
from scipy.io.wavfile import read as wav_read

from audio import (
    generate_combined_wav_bytes_and_data,
    generate_sine_wave,
    strongest_peaks,
    transform_spectrum,
)


# generate sine wave tests
def test_generate_sine_wave_returns_buffer():
    """Test that generate_sine_wave returns the same buffer object it was given"""

    time_array = np.linspace(0, 0.1, 800, False)  # dummy data
    wave_buffer = np.zeros_like(time_array)  # array of 800 zeroes

    result = generate_sine_wave(440, 0.5, time_array, wave_buffer)

    assert result is wave_buffer


def test_generate_sine_wave_modifies_buffer():
    """Test that generate_sine_wave modifies the wave_buffer (not all zeros)"""

    time_array = np.linspace(0, 0.1, 800, False)  # dummy data
    wave_buffer = np.zeros_like(time_array)  # array of 800 zeroes

    generate_sine_wave(440, 0.5, time_array, wave_buffer)

    assert not np.all(wave_buffer == 0)


# transform spectrum tests
@pytest.mark.parametrize(
    ("algorithm", "params", "expected"),
    [
        ("linear", {"offset": 50}, [150, 250]),
        ("inverse", {"scale": 1000, "shift": 100}, [5, 10 / 3]),
        ("modulo", {"factor": 3, "modulus": 250, "base": 20}, [70, 120]),
    ],
)
def test_transform_spectrum_maps_frequencies(algorithm, params, expected):
    peaks = transform_spectrum([(100, 1), (200, 1)], algorithm=algorithm, **params)

    assert [peak["frequency"] for peak in peaks] == pytest.approx(expected)


def test_transform_spectrum_scales_amplitudes_and_keeps_order():
    peaks = transform_spectrum([(200, 5), (100, 50), (300, 0)])

    assert [peak["mz"] for peak in peaks] == [200, 100, 300]
    assert [peak["intensity"] for peak in peaks] == [5, 50, 0]
    assert [peak["amplitude_linear"] for peak in peaks] == pytest.approx([0.1, 1, 0])
    assert [peak["amplitude_db"] for peak in peaks] == pytest.approx([-20, 0, -np.inf])


def test_transform_spectrum_rejects_unknown_algorithm():
    with pytest.raises(ValueError, match="Unknown algorithm: fourier"):
        transform_spectrum([(100, 1)], algorithm="fourier")


@pytest.mark.parametrize(
    ("mz", "algorithm", "params"),
    [
        (1e-310, "inverse", {"scale": 1e6, "shift": 0}),
        (1e308, "modulo", {}),
    ],
)
def test_transform_spectrum_rejects_non_finite_frequency(mz, algorithm, params):
    with pytest.raises(ValueError, match="non-finite frequency"):
        transform_spectrum([(mz, 1)], algorithm=algorithm, **params)


def test_strongest_peaks_breaks_ties_by_mz_and_returns_mz_order():
    peaks = transform_spectrum([(400, 5), (100, 1), (300, 5), (200, 10)])

    assert [peak["mz"] for peak in strongest_peaks(peaks, 2)] == [200, 300]
    assert [peak["mz"] for peak in strongest_peaks(peaks, 10)] == [100, 200, 300, 400]


def test_non_positive_frequencies_are_silent_but_returned():
    wav_buffer, peaks = generate_combined_wav_bytes_and_data(
        [(100, 1), (200, 1)], offset=-200, duration=0.1, sample_rate=8000
    )
    _, data = wav_read(wav_buffer)

    assert [peak["frequency"] for peak in peaks] == [-100, 0]
    assert not np.any(data)


# generate combined wav bytes and data tests
def test_generate_combined_wav_bytes_and_data_basic():
    """Test that generate_combined_wav_bytes_and_data returns valid WAV buffer and transformation data"""
    spectrum_data = [(100, 0.5), (200, 0.3)]
    wav_buffer, transformed_data = generate_combined_wav_bytes_and_data(
        spectrum_data,
        duration=0.1,  # Short duration for fast test
        sample_rate=8000,  # Low sample rate for fast test
        algorithm="linear",
    )

    # Should return a BytesIO buffer
    assert hasattr(wav_buffer, "read")
    assert hasattr(wav_buffer, "seek")

    # Buffer should have content
    wav_buffer.seek(0)
    content = wav_buffer.read()
    assert len(content) > 0

    # Should return transformation data
    assert isinstance(transformed_data, list)
    assert len(transformed_data) == 2  # Same length as input spectrum

    # Each data point should have expected fields
    for item in transformed_data:
        assert "mz" in item
        assert "frequency" in item
        assert "intensity" in item
        assert "amplitude_linear" in item
        assert "amplitude_db" in item


def test_generate_combined_wav_bytes_default_is_int16():
    """Default (hq=False) writes int16 PCM."""
    spectrum_data = [(100, 0.5), (200, 0.3)]
    wav_buffer, _ = generate_combined_wav_bytes_and_data(
        spectrum_data, duration=0.1, sample_rate=8000, algorithm="linear"
    )
    _, data = wav_read(wav_buffer)
    assert data.dtype == np.int16


def test_generate_combined_wav_bytes_hq_is_float32():
    """hq=True writes float32 IEEE PCM."""
    spectrum_data = [(100, 0.5), (200, 0.3)]
    wav_buffer, _ = generate_combined_wav_bytes_and_data(
        spectrum_data, duration=0.1, sample_rate=8000, algorithm="linear", hq=True
    )
    _, data = wav_read(wav_buffer)
    assert data.dtype == np.float32
