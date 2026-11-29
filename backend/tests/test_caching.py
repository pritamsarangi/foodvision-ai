from io import BytesIO
from types import SimpleNamespace
from unittest.mock import patch
from PIL import Image
from fastapi.testclient import TestClient

from app.main import app
from app.services.cache_service import (
    InMemoryLRUCache,
    compute_image_hash,
)

client = TestClient(app)


def _make_dummy_image_bytes(color: str = "green") -> bytes:
    img = Image.new("RGB", (224, 224), color=color)
    buf = BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_first_request_is_cache_miss_and_second_is_cache_hit():
    """
    Verifies that the first prediction for an image is a cache MISS,
    and subsequent requests for the identical image are cache HITS (bypassing model inference).
    """
    image_bytes = _make_dummy_image_bytes(color="red")
    fake_top_5 = [
        {"food_name": "Sushi", "confidence": 0.98},
        {"food_name": "Sashimi", "confidence": 0.01},
        {"food_name": "Onigiri", "confidence": 0.005},
        {"food_name": "Miso Soup", "confidence": 0.003},
        {"food_name": "Edamame", "confidence": 0.002},
    ]

    with patch("app.main.predict_image", return_value=fake_top_5) as mock_predict:
        with patch("app.main.save_prediction") as mock_save:
            mock_save.return_value = SimpleNamespace(id="pred_sushi_1")

            # Request 1: Must be a Cache MISS
            res1 = client.post(
                "/api/v1/predict",
                files={"file": ("sushi.jpg", image_bytes, "image/jpeg")},
            )
            assert res1.status_code == 200
            assert res1.headers["X-Cache"] == "MISS"
            assert mock_predict.call_count == 1

            # Request 2: Same image must be a Cache HIT and NOT invoke predict_image again!
            res2 = client.post(
                "/api/v1/predict",
                files={"file": ("sushi.jpg", image_bytes, "image/jpeg")},
            )
            assert res2.status_code == 200
            assert res2.headers["X-Cache"] == "HIT"
            assert mock_predict.call_count == 1  # Still 1! Model forward pass was bypassed!
            assert res2.json()["food_name"] == "Sushi"


def test_different_images_produce_independent_cache_entries():
    """Verifies different images hash to distinct keys and do not collide."""
    img_a = _make_dummy_image_bytes(color="yellow")
    img_b = _make_dummy_image_bytes(color="purple")

    assert compute_image_hash(img_a) != compute_image_hash(img_b)

    top_5_a = [
        {"food_name": "Banana", "confidence": 0.99},
        {"food_name": "Lemon", "confidence": 0.01},
        {"food_name": "Mango", "confidence": 0.0},
        {"food_name": "Pineapple", "confidence": 0.0},
        {"food_name": "Apple", "confidence": 0.0},
    ]
    top_5_b = [
        {"food_name": "Eggplant", "confidence": 0.95},
        {"food_name": "Plum", "confidence": 0.03},
        {"food_name": "Grape", "confidence": 0.01},
        {"food_name": "Fig", "confidence": 0.005},
        {"food_name": "Berry", "confidence": 0.005},
    ]

    with patch("app.main.predict_image", side_effect=[top_5_a, top_5_b]) as mock_predict:
        with patch("app.main.save_prediction") as mock_save:
            mock_save.return_value = SimpleNamespace(id="pred_unique")

            res_a = client.post(
                "/api/v1/predict", files={"file": ("a.jpg", img_a, "image/jpeg")}
            )
            assert res_a.headers["X-Cache"] == "MISS"
            assert res_a.json()["food_name"] == "Banana"

            res_b = client.post(
                "/api/v1/predict", files={"file": ("b.jpg", img_b, "image/jpeg")}
            )
            assert res_b.headers["X-Cache"] == "MISS"
            assert res_b.json()["food_name"] == "Eggplant"
            assert mock_predict.call_count == 2


def test_in_memory_lru_eviction_policy():
    """Verifies that InMemoryLRUCache evicts the least recently used entry when maxsize is exceeded."""
    lru = InMemoryLRUCache(maxsize=2)
    fake_data = [{"food_name": "Test", "confidence": 1.0}]

    lru.set("key1", fake_data)
    lru.set("key2", fake_data)

    # Access key1 so key2 becomes the least recently used
    assert lru.get("key1") is not None

    # Insert key3 -> should evict key2
    lru.set("key3", fake_data)

    assert lru.get("key1") is not None
    assert lru.get("key3") is not None
    assert lru.get("key2") is None  # Evicted!


def test_cache_metrics_in_prometheus():
    """Verifies that cache hits and misses are properly reflected in /metrics."""
    metrics_res = client.get("/metrics")
    assert metrics_res.status_code == 200
    assert "foodvision_cache_hits_total" in metrics_res.text
    assert "foodvision_cache_misses_total" in metrics_res.text