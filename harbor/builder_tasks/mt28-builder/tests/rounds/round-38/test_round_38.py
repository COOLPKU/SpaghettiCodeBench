import math
import pytest

def test_output_pair_metrics():
    from statekind import total_variation, output_pair_metrics
    report=output_pair_metrics([[1,0],[0,1]],[[0,1],[1,0]],[1,0])
    assert report == {"overlap":0.0,"fidelity":0.0,"total_variation":1.0,"euclidean":math.sqrt(2)}
