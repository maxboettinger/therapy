from therapy.kvs.scrape import build_kvs_payload


def test_build_kvs_payload_wraps_records_with_source():
    recs = [{"source": "kvs", "name": "Behrens"}]
    assert build_kvs_payload(recs) == {"source": "kvs", "providers": recs}


def test_build_kvs_payload_empty():
    assert build_kvs_payload([]) == {"source": "kvs", "providers": []}
