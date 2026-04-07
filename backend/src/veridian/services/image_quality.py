"""Image quality assessment service per TDD 6.4.

Checks: resolution (min 1024x768), blur detection (Laplacian variance > 100),
brightness (mean pixel 50-240), file size (50KB-10MB), file integrity.
"""
import io
from dataclasses import dataclass, field

import structlog
from PIL import Image

logger = structlog.get_logger()

MIN_WIDTH = 1024
MIN_HEIGHT = 768
MIN_FILE_SIZE = 50_000  # 50 KB
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
MIN_BRIGHTNESS = 50
MAX_BRIGHTNESS = 240
MIN_BLUR_SCORE = 100.0  # Laplacian variance threshold


@dataclass
class QualityResult:
    overall_score: float
    passed: bool
    rejection_reasons: list[str] = field(default_factory=list)
    details: dict = field(default_factory=dict)


def assess_image_quality(image_bytes: bytes) -> QualityResult:
    """Run all quality checks on raw image bytes. Returns QualityResult."""
    reasons: list[str] = []
    details: dict = {}
    scores: list[float] = []

    # --- File size check ---
    file_size = len(image_bytes)
    details["file_size_bytes"] = file_size

    if file_size == 0:
        return QualityResult(
            overall_score=0.0,
            passed=False,
            rejection_reasons=["Invalid image: empty file"],
            details=details,
        )

    if file_size > MAX_FILE_SIZE:
        reasons.append(f"File size too large: {file_size} bytes (max {MAX_FILE_SIZE})")
        scores.append(0.0)
    elif file_size < MIN_FILE_SIZE:
        reasons.append(f"File size too small: {file_size} bytes (min {MIN_FILE_SIZE})")
        scores.append(0.3)
    else:
        scores.append(1.0)

    # --- File integrity / decode ---
    try:
        img = Image.open(io.BytesIO(image_bytes))
        img.load()  # Force full decode
    except Exception:
        return QualityResult(
            overall_score=0.0,
            passed=False,
            rejection_reasons=reasons + ["File integrity check failed: invalid or corrupt image"],
            details=details,
        )

    # --- Resolution check ---
    width, height = img.size
    details["resolution"] = f"{width}x{height}"

    if width < MIN_WIDTH or height < MIN_HEIGHT:
        reasons.append(
            f"Resolution too low: {width}x{height} (min {MIN_WIDTH}x{MIN_HEIGHT})"
        )
        scores.append(0.0)
    else:
        scores.append(1.0)

    # --- Blur detection (Laplacian variance) ---
    blur_score = _compute_blur_score(img)
    details["blur_score"] = round(blur_score, 2)

    if blur_score < MIN_BLUR_SCORE:
        reasons.append(f"Image too blurry: Laplacian variance {blur_score:.1f} (min {MIN_BLUR_SCORE})")
        scores.append(blur_score / MIN_BLUR_SCORE)
    else:
        scores.append(1.0)

    # --- Brightness check ---
    mean_brightness = _compute_mean_brightness(img)
    details["brightness"] = round(mean_brightness, 2)

    if mean_brightness < MIN_BRIGHTNESS:
        reasons.append(f"Image too dark: mean brightness {mean_brightness:.1f} (min {MIN_BRIGHTNESS})")
        scores.append(mean_brightness / MIN_BRIGHTNESS)
    elif mean_brightness > MAX_BRIGHTNESS:
        reasons.append(f"Image too bright: mean brightness {mean_brightness:.1f} (max {MAX_BRIGHTNESS})")
        scores.append(MAX_BRIGHTNESS / mean_brightness)
    else:
        scores.append(1.0)

    overall = sum(scores) / len(scores) if scores else 0.0
    passed = len(reasons) == 0

    result = QualityResult(
        overall_score=round(overall, 2),
        passed=passed,
        rejection_reasons=reasons,
        details=details,
    )

    logger.info(
        "image_quality_assessed",
        passed=passed,
        score=result.overall_score,
        reasons=reasons,
    )

    return result


def _compute_blur_score(img: Image.Image) -> float:
    """Compute Laplacian variance as a sharpness metric.

    Uses a simple 3x3 Laplacian kernel convolution on the grayscale image.
    Higher variance = sharper image.
    """
    gray = img.convert("L")
    # Downsample for performance on very large images
    if gray.width > 1024:
        ratio = 1024 / gray.width
        gray = gray.resize((1024, int(gray.height * ratio)))

    pixels = list(gray.tobytes())
    w, h = gray.size

    if w < 3 or h < 3:
        return 0.0

    # Laplacian kernel: [0, 1, 0], [1, -4, 1], [0, 1, 0]
    laplacian_values = []
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            idx = y * w + x
            val = (
                pixels[idx - w]
                + pixels[idx - 1]
                + pixels[idx + 1]
                + pixels[idx + w]
                - 4 * pixels[idx]
            )
            laplacian_values.append(val)

    if not laplacian_values:
        return 0.0

    mean = sum(laplacian_values) / len(laplacian_values)
    variance = sum((v - mean) ** 2 for v in laplacian_values) / len(laplacian_values)
    return variance


def _compute_mean_brightness(img: Image.Image) -> float:
    """Compute mean pixel brightness (grayscale)."""
    gray = img.convert("L")
    pixels = list(gray.tobytes())
    if not pixels:
        return 0.0
    return sum(pixels) / len(pixels)
