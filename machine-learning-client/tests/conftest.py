import pytest
import app


@pytest.fixture
def client():
    app.app.config.update(TESTING=True)
    return app.app.test_client()
