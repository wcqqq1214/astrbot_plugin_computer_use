"""Unit tests for model profiles and screenshot coordinate scaling."""

from __future__ import annotations

import base64
import io
import unittest

from PIL import Image

from src.image_utils import map_coordinates, prepare_screenshot
from src.model_profile import resolve_profile


class ModelProfileAndImageTest(unittest.TestCase):
    def test_deepseek_profile_defaults_to_image_pixels(self) -> None:
        profile, coord_mode = resolve_profile("deepseek", "auto")
        self.assertEqual(profile.name, "deepseek")
        self.assertEqual(coord_mode, "image_pixels")
        self.assertTrue(profile.prefer_ax_tokens)
        self.assertIn("element_token", profile.system_instructions)

        gemini, g_mode = resolve_profile("gemini", "auto")
        self.assertEqual(gemini.name, "gemini")
        self.assertEqual(g_mode, "normalized_1000")

        _, override = resolve_profile("deepseek", "normalized_1000")
        self.assertEqual(override, "normalized_1000")

    def test_prepare_screenshot_and_coordinate_mapping(self) -> None:
        buf = io.BytesIO()
        Image.new("RGB", (2560, 1600), color=(20, 40, 60)).save(buf, format="PNG")
        scaled = prepare_screenshot(buf.getvalue(), max_edge=1280)
        self.assertEqual(scaled.orig_width, 2560)
        self.assertEqual(scaled.orig_height, 1600)
        self.assertEqual(scaled.width, 1280)
        self.assertEqual(scaled.height, 800)
        self.assertAlmostEqual(scaled.scale_x, 2.0)
        self.assertAlmostEqual(scaled.scale_y, 2.0)
        self.assertTrue(base64.b64decode(scaled.base64_data))

        px, py = map_coordinates(640, 400, coord_mode="image_pixels", scaled=scaled)
        self.assertEqual((px, py), (1280.0, 800.0))

        nx, ny = map_coordinates(500, 500, coord_mode="normalized_1000", scaled=scaled)
        self.assertEqual((nx, ny), (1280.0, 800.0))

        cx, cy = map_coordinates(9999, -10, coord_mode="image_pixels", scaled=scaled)
        self.assertEqual((cx, cy), (2559.0, 0.0))
