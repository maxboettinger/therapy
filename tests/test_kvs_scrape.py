import pytest

from therapy.kvs.scrape import ALLOWED_RADII, build_kvs_payload, scrape_kvs


def test_allowed_radii_exact():
    assert ALLOWED_RADII == ("-SAXONY-", "3", "5", "10", "15", "20", "25", "30", "50")


def test_allowed_radii_does_not_contain_1():
    assert "1" not in ALLOWED_RADII


def test_scrape_kvs_rejects_radius_1():
    """radius='1' is not in ALLOWED_RADII — must raise ValueError before any browser launch."""
    with pytest.raises(ValueError, match="radius must be one of"):
        scrape_kvs("04103", "1")


def test_build_kvs_payload_wraps_records_with_source():
    recs = [{"source": "kvs", "name": "Behrens"}]
    assert build_kvs_payload(recs) == {"source": "kvs", "providers": recs}


def test_build_kvs_payload_empty():
    assert build_kvs_payload([]) == {"source": "kvs", "providers": []}
