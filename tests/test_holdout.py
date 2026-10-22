from trading_lab.store import Store
from trading_lab.validation import claim_holdout


def test_sealed_test_is_single_candidate_and_no_overlapping_campaign(tmp_path):
    store=Store(tmp_path/"db")
    assert claim_holdout(store,"protocol-a","candidate-a",10000,20000)
    assert claim_holdout(store,"protocol-a","candidate-a",10000,20000)
    assert not claim_holdout(store,"protocol-a","candidate-b",10000,20000)
    assert not claim_holdout(store,"protocol-b","candidate-c",15000,25000)
    assert claim_holdout(store,"protocol-c","candidate-d",24000,34000)
