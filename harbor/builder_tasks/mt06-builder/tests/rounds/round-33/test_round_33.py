
def test_limit_must_be_positive_integer():
    import pytest
    from edgeflow import BodyLimitMiddleware

    async def app(scope, receive, send):
        pass

    with pytest.raises(ValueError, match="positive integer"):
        BodyLimitMiddleware(app, limit=0)
    with pytest.raises(ValueError, match="positive integer"):
        BodyLimitMiddleware(app, limit="3")
    with pytest.raises(ValueError, match="positive integer"):
        BodyLimitMiddleware(app, limit=True)
