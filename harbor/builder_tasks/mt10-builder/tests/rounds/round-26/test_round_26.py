def test_mt10_round_26(tmp_path, capsys):
    from profilerpt import validate_speedscope
    import pytest
    value = {'profiles':[{'type':'sampled','samples':[[0]],'weights':[2.0]}]}
    assert validate_speedscope(value) is value
    for weights in ([-1], [True], [float('nan')], [1,2]):
        with pytest.raises(ValueError):
            validate_speedscope({'profiles':[{'type':'sampled','samples':[[0]],'weights':weights}]})
