"""Project/IFC loading helpers exposed as addon commands."""

from __future__ import annotations

import json
import os
from typing import Dict

from . import register_command


@register_command("load_ifc_filepath", description="Load an IFC file into Blender via absolute path")
def load_ifc_filepath(
    filepath: str,
    use_relative_path: bool = False,
    start_fresh_session: bool = False,
) -> Dict[str, str]:
    """Load an IFC file into the current Blender/Bonsai session."""
    if not filepath:
        raise ValueError("filepath must be provided")

    abs_path = os.path.abspath(filepath)
    if not os.path.exists(abs_path):
        raise FileNotFoundError(f"IFC file not found: {abs_path}")

    import bpy

    result = bpy.ops.bim.load_project(
        filepath=abs_path,
        use_relative_path=use_relative_path,
        should_start_fresh_session=start_fresh_session,
    )

    if "FINISHED" not in result:
        raise RuntimeError(f"Failed to load IFC project: {result}")

    return {"filepath": abs_path}


@register_command("load_ifc_from_config", description="Load an IFC file using a JSON config file")
def load_ifc_from_config(config_path: str) -> Dict[str, str]:
    """Load IFC project using parameters stored in a JSON file."""
    if not config_path:
        raise ValueError("config_path must be provided")

    abs_config = os.path.abspath(config_path)
    if not os.path.exists(abs_config):
        raise FileNotFoundError(f"Config file not found: {abs_config}")

    with open(abs_config, "r", encoding="utf-8") as handle:
        try:
            config_data = json.load(handle)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON in {abs_config}: {exc}") from exc

    if not isinstance(config_data, dict):
        raise ValueError("Config JSON must be an object with IFC settings")

    filepath = config_data.get("filepath") or config_data.get("ifc_path")
    if not filepath:
        raise ValueError("Config JSON must include a 'filepath' pointing to the IFC file")

    use_relative_path = bool(config_data.get("use_relative_path", False))
    start_fresh = bool(
        config_data.get(
            "start_fresh_session",
            config_data.get("should_start_fresh_session", False),
        )
    )

    if not filepath:
        raise ValueError("filepath must be provided")

    abs_path = os.path.abspath(filepath)
    if not os.path.exists(abs_path):
        raise FileNotFoundError(f"IFC file not found: {abs_path}")

    import bpy

    result = bpy.ops.bim.load_project(
        filepath=abs_path,
        use_relative_path=use_relative_path,
        should_start_fresh_session=start_fresh,
    )

    if "FINISHED" not in result:
        raise RuntimeError(f"Failed to load IFC project: {result}")

    return {"filepath": abs_path}
