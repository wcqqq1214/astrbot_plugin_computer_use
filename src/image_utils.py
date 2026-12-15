"""Screenshot pre-scaling and coordinate mapping helpers."""

from __future__ import annotations

import base64
import io
from dataclasses import dataclass
from typing import Literal

from PIL import Image

CoordinateMode = Literal["image_pixels", "normalized_1000"]


@dataclass(frozen=True)
class ScaledImage:
    """Screenshot image ready for LLM consumption with exact coordinate scale factors."""

    base64_data: str
    mime_type: str
    orig_width: int
    orig_height: int
    width: int
    height: int
    scale_x: float
    scale_y: float


def prepare_screenshot(
    raw_bytes_or_b64: bytes | str,
    *,
    max_edge: int = 1280,
    prefer_jpeg: bool = False,
    jpeg_quality: int = 85,
) -> ScaledImage:
    """Decode a PNG/JPEG screenshot and downscale if it exceeds ``max_edge``.

    Pre-scaling to ``<= max_edge`` ensures AstrBot's ToolLoopAgentRunner does not
    compress the image again and inject approximate scale-multiplier warnings.
    """
    if isinstance(raw_bytes_or_b64, str):
        payload = raw_bytes_or_b64
        if payload.startswith("data:image") and "," in payload:
            payload = payload.split(",", 1)[1]
        raw_bytes = base64.b64decode(payload)
    else:
        raw_bytes = bytes(raw_bytes_or_b64)

    with Image.open(io.BytesIO(raw_bytes)) as img:
        orig_w, orig_h = img.size
        target_w, target_h = orig_w, orig_h
        max_dim = max(orig_w, orig_h)
        if max_edge > 0 and max_dim > max_edge:
            ratio = max_edge / max_dim
            target_w = max(1, round(orig_w * ratio))
            target_h = max(1, round(orig_h * ratio))

        if (target_w, target_h) != (orig_w, orig_h):
            resized = img.resize((target_w, target_h), Image.Resampling.LANCZOS)
        else:
            resized = img.copy()

        out = io.BytesIO()
        if prefer_jpeg:
            if resized.mode in ("RGBA", "LA", "P"):
                resized = resized.convert("RGB")
            resized.save(out, format="JPEG", quality=max(30, min(95, jpeg_quality)))
            mime = "image/jpeg"
        else:
            resized.save(out, format="PNG", optimize=True)
            mime = "image/png"

    encoded = base64.b64encode(out.getvalue()).decode("ascii")
    return ScaledImage(
        base64_data=encoded,
        mime_type=mime,
        orig_width=orig_w,
        orig_height=orig_h,
        width=target_w,
        height=target_h,
        scale_x=orig_w / target_w if target_w else 1.0,
        scale_y=orig_h / target_h if target_h else 1.0,
    )


def map_coordinates(
    x: float,
    y: float,
    *,
    coord_mode: CoordinateMode,
    scaled: ScaledImage | None,
) -> tuple[float, float]:
    """Map model-supplied coordinates back into the driver's screenshot pixel space."""
    if scaled is None:
        return x, y
    if coord_mode == "normalized_1000":
        mapped_x = (max(0.0, min(1000.0, float(x))) / 1000.0) * scaled.orig_width
        mapped_y = (max(0.0, min(1000.0, float(y))) / 1000.0) * scaled.orig_height
    else:
        mapped_x = float(x) * scaled.scale_x
        mapped_y = float(y) * scaled.scale_y

    clamped_x = max(0.0, min(float(max(0, scaled.orig_width - 1)), mapped_x))
    clamped_y = max(0.0, min(float(max(0, scaled.orig_height - 1)), mapped_y))
    return round(clamped_x, 1), round(clamped_y, 1)
