import pytest

from bikestore import build_database


@pytest.fixture(scope="session")
def con():
    connection = build_database()
    yield connection
    connection.close()
