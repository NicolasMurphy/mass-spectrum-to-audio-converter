import pytest

from db import get_db_cursor, get_massbank_peaks, get_random_compound_name


def test_get_massbank_peaks():
    """Test get_massbank_peaks with local database"""
    result = get_massbank_peaks("caffeine")

    assert len(result["spectrum"]) > 0
    assert result["accession"] is not None
    assert "caffeine" in result["compound_name"].lower()


def test_get_massbank_peaks_not_found():
    with pytest.raises(ValueError):
        get_massbank_peaks("nonexistentcompound")


def test_get_massbank_peaks_case_insensitive():
    spectrum_lower = get_massbank_peaks("caffeine")["spectrum"]
    spectrum_upper = get_massbank_peaks("CAFFEINE")["spectrum"]
    assert spectrum_lower == spectrum_upper


@pytest.mark.parametrize("compound", ["glucose", "aspirin", "biotin", "tryptophan"])
def test_peak_count_table_matches_fetched_spectrum(compound):
    data = get_massbank_peaks(compound)

    with get_db_cursor() as cursor:
        cursor.execute(
            "SELECT peaks FROM accession_peak_counts WHERE accession = %s",
            (data["accession"],),
        )
        row = cursor.fetchone()

    assert row is not None
    assert row[0] == len(data["spectrum"])


def test_random_compounds_match_source_tables():
    with get_db_cursor() as cursor:
        cursor.execute(
            """
            SELECT LOWER(ca.compound_name), MAX(apc.peaks)
            FROM compound_accessions ca
            JOIN accession_peak_counts apc ON apc.accession = ca.accession
            WHERE ca.compound_name NOT LIKE ' %'
            AND ca.compound_name NOT LIKE '% '
            GROUP BY LOWER(ca.compound_name)
            """
        )
        expected = cursor.fetchall()

        cursor.execute("SELECT LOWER(compound_name), peaks FROM random_compounds")
        actual = cursor.fetchall()

    assert len(actual) == 34_489
    assert sorted(actual) == sorted(expected)


@pytest.mark.parametrize(
    ("min_peaks", "max_peaks"), [(None, None), (5, None), (None, 5), (12, 12)]
)
def test_random_compound_matches_filters(min_peaks, max_peaks):
    name = get_random_compound_name(min_peaks, max_peaks)

    assert name is not None
    peaks = len(get_massbank_peaks(name)["spectrum"])
    assert min_peaks is None or peaks >= min_peaks
    assert max_peaks is None or peaks <= max_peaks


def test_random_compound_returns_none_without_a_match():
    assert get_random_compound_name(min_peaks=352, max_peaks=352) is None


# docker-compose exec app python -m pytest tests/ -v
# docker-compose exec app python -m pytest tests/ --cov=. --cov-report=term-missing
