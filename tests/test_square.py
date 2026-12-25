import pytest
from fastapi.testclient import TestClient

from app.main import app, square

client = TestClient(app)


@pytest.mark.parametrize(
    ("number", "expected"),
    [(0, 0), (-3, 9), (4, 16), (7, 49)],
)
def test_square_function(number, expected):
    assert square(number) == expected


def test_square_route():
    response = client.get("/square/4")
    assert response.status_code == 200
    assert response.json() == {"result": 16}


def test_square_route_rejects_text():
    response = client.get("/square/abc")
    assert response.status_code == 422
