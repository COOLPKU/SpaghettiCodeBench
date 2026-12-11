import math
import pytest

def test_weighted_pairwise_report():
    from statekind import weighted_pairwise_report
    r=weighted_pairwise_report([[1,0],[0,1]],[0.25,0.75])
    assert len(r)==1 and r[0][:3] == (0,1,0.1875)
    with pytest.raises(ValueError): weighted_pairwise_report([[1,0]],[1,0])
