import math
import pytest

def test_pairwise_report():
    from statekind import pairwise_report
    r=pairwise_report([[1,0],[0,1],[0.5,0.5]])
    assert [(i,j) for i,j,_ in r] == [(0,1),(0,2),(1,2)]
    assert pairwise_report([[1]]) == []
