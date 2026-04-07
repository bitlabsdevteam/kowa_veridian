"""Tests for image quality assessment service — Task 4."""
import io

import pytest
from PIL import Image


def _make_image(width: int = 2048, height: int = 1536, brightness: int = 128) -> bytes:
    """Create a test image with specified properties and high-frequency texture."""
    import numpy as np

    rng = np.random.RandomState(42)
    # Noise centered on target brightness with ±40 spread — lots of Laplacian variance
    noise = rng.randint(-40, 41, size=(height, width, 3))
    arr = np.clip(brightness + noise, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


def _make_blurry_image(width: int = 2048, height: int = 1536) -> bytes:
    """Create a uniformly colored (blurry) image."""
    img = Image.new("RGB", (width, height), color=(128, 128, 128))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


class TestAssessImageQuality:
    def test_good_image_passes(self):
        from veridian.services.image_quality import QualityResult, assess_image_quality

        image_bytes = _make_image(2048, 1536, brightness=128)
        result = assess_image_quality(image_bytes)

        assert isinstance(result, QualityResult)
        assert result.passed is True
        assert result.overall_score > 0.0
        assert result.rejection_reasons == []

    def test_too_small_resolution_fails(self):
        from veridian.services.image_quality import assess_image_quality

        image_bytes = _make_image(640, 480)
        result = assess_image_quality(image_bytes)

        assert result.passed is False
        assert any("resolution" in r.lower() for r in result.rejection_reasons)

    def test_width_ok_height_too_small_fails(self):
        from veridian.services.image_quality import assess_image_quality

        image_bytes = _make_image(1200, 600)
        result = assess_image_quality(image_bytes)

        assert result.passed is False
        assert any("resolution" in r.lower() for r in result.rejection_reasons)

    def test_blurry_image_fails(self):
        from veridian.services.image_quality import assess_image_quality

        image_bytes = _make_blurry_image()
        result = assess_image_quality(image_bytes)

        assert result.passed is False
        assert any("blur" in r.lower() for r in result.rejection_reasons)

    def test_too_dark_image_fails(self):
        from veridian.services.image_quality import assess_image_quality

        image_bytes = _make_image(2048, 1536, brightness=20)
        result = assess_image_quality(image_bytes)

        assert result.passed is False
        assert any("brightness" in r.lower() or "dark" in r.lower() for r in result.rejection_reasons)

    def test_too_bright_image_fails(self):
        from veridian.services.image_quality import assess_image_quality

        image_bytes = _make_image(2048, 1536, brightness=250)
        result = assess_image_quality(image_bytes)

        assert result.passed is False
        assert any("brightness" in r.lower() or "bright" in r.lower() for r in result.rejection_reasons)

    def test_too_large_file_fails(self):
        from veridian.services.image_quality import assess_image_quality

        # 10MB+ of data — won't parse as an image, but should fail on size first
        result = assess_image_quality(b"\xff\xd8\xff\xe0" + b"\x00" * (10 * 1024 * 1024 + 1))

        assert result.passed is False
        assert any("file size" in r.lower() or "large" in r.lower()
                    for r in result.rejection_reasons)

    def test_corrupt_bytes_fails(self):
        from veridian.services.image_quality import assess_image_quality

        result = assess_image_quality(b"this is not an image at all")

        assert result.passed is False
        assert any("integrity" in r.lower() or "corrupt" in r.lower() or "invalid" in r.lower()
                    for r in result.rejection_reasons)

    def test_empty_bytes_fails(self):
        from veridian.services.image_quality import assess_image_quality

        result = assess_image_quality(b"")

        assert result.passed is False

    def test_result_has_details_dict(self):
        from veridian.services.image_quality import assess_image_quality

        image_bytes = _make_image()
        result = assess_image_quality(image_bytes)

        assert isinstance(result.details, dict)
        assert "resolution" in result.details
        assert "blur_score" in result.details
        assert "brightness" in result.details
        assert "file_size_bytes" in result.details

    def test_png_image_passes(self):
        import numpy as np

        from veridian.services.image_quality import assess_image_quality

        rng = np.random.RandomState(99)
        arr = np.clip(128 + rng.randint(-40, 41, size=(1536, 2048, 3)), 0, 255).astype(np.uint8)
        img = Image.fromarray(arr)
        buf = io.BytesIO()
        img.save(buf, format="PNG")

        result = assess_image_quality(buf.getvalue())
        assert result.passed is True
