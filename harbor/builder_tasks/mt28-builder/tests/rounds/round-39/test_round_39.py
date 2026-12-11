import math
import pytest

def test_distribution_report():
    from statekind import total_variation, distribution_report
    r=distribution_report([1,0],[0.5,0.5])
    assert list(r) == ["overlap","fidelity","total_variation","euclidean","purity_a","purity_b","entropy_a","entropy_b"]
    assert r["total_variation"] == 0.5 and r["entropy_b"] == 1
