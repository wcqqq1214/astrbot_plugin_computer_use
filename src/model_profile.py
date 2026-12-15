"""Model adapter profiles for Computer Use (DeepSeek-first, extensible to others)."""

from __future__ import annotations

from dataclasses import dataclass

from .image_utils import CoordinateMode


@dataclass(frozen=True)
class ModelProfile:
    """Prompt and coordinate conventions for a multimodal model family."""

    name: str
    default_coordinate_mode: CoordinateMode
    prefer_ax_tokens: bool
    system_instructions: str


_DEEPSEEK_INSTRUCTIONS = (
    "You have local desktop Computer Use tools bridged via cua-driver.\n"
    "Follow this workflow carefully:\n"
    "1. Call `cu_list_windows` first to discover `pid`, `window_id`, and `app_name`.\n"
    "2. Call `cu_observe` on a specific window (`pid` + `window_id`) to get both the "
    "Accessibility element tree (`element_token` such as `s00000001:12`) and a screenshot.\n"
    '3. Prefer `element_token` with `delivery_mode="background"` in `cu_click` and `cu_type` '
    "whenever an element exists in the tree—this avoids stealing focus from the user's WebChat.\n"
    "4. Only fall back to `(x, y)` coordinates on canvas, video, WebGL, or custom UI surfaces "
    "missing from the tree. Coordinates are in pixels of the latest screenshot returned by `cu_observe`.\n"
    "5. After mutating actions, call `cu_observe` again to verify the UI actually updated.\n"
    "6. Respect per-app approval cards and blocked applications; never attempt to bypass denials."
)

_GENERIC_INSTRUCTIONS = (
    "You have local desktop Computer Use tools bridged via cua-driver. "
    "Start with `cu_list_windows`, inspect a target window via `cu_observe`, prefer `element_token` "
    "when listed in the accessibility tree, and fall back to coordinates from the latest screenshot. "
    "Verify state changes with `cu_observe` after acting."
)

_CLAUDE_INSTRUCTIONS = (
    _GENERIC_INSTRUCTIONS
    + " Express pixel coordinates directly in the dimensions of the returned screenshot."
)

_GEMINI_INSTRUCTIONS = (
    "You have local desktop Computer Use tools bridged via cua-driver. "
    "Start with `cu_list_windows`, inspect a target window via `cu_observe`, prefer `element_token` "
    "when available, and when using `(x, y)` coordinates, output coordinates according to the active "
    "coordinate mode (0-1000 normalized grid when normalized_1000 is active)."
)

PROFILES: dict[str, ModelProfile] = {
    "deepseek": ModelProfile(
        name="deepseek",
        default_coordinate_mode="image_pixels",
        prefer_ax_tokens=True,
        system_instructions=_DEEPSEEK_INSTRUCTIONS,
    ),
    "generic": ModelProfile(
        name="generic",
        default_coordinate_mode="image_pixels",
        prefer_ax_tokens=True,
        system_instructions=_GENERIC_INSTRUCTIONS,
    ),
    "claude": ModelProfile(
        name="claude",
        default_coordinate_mode="image_pixels",
        prefer_ax_tokens=True,
        system_instructions=_CLAUDE_INSTRUCTIONS,
    ),
    "gemini": ModelProfile(
        name="gemini",
        default_coordinate_mode="normalized_1000",
        prefer_ax_tokens=True,
        system_instructions=_GEMINI_INSTRUCTIONS,
    ),
}


def resolve_profile(
    profile_name: str | None,
    coordinate_mode_override: str | None = "auto",
) -> tuple[ModelProfile, CoordinateMode]:
    """Resolve the active model profile and effective coordinate mode."""
    key = (profile_name or "deepseek").strip().lower()
    profile = PROFILES.get(key, PROFILES["deepseek"])
    if coordinate_mode_override == "image_pixels":
        return profile, "image_pixels"
    if coordinate_mode_override == "normalized_1000":
        return profile, "normalized_1000"
    return profile, profile.default_coordinate_mode
