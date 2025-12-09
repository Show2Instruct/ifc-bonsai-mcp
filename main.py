# For MCP inspector, Run: npx @modelcontextprotocol/inspector uv --directory . run main.py
"""CLI entry point for the Blender MCP server with optional IFC preload."""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import List, Sequence, Tuple

from blender_mcp.server import logger, main as server_main
from blender_mcp.mcp_functions.api_tools import load_ifc_file as _tool_load_ifc


def _create_empty_ifc_file(path: str, schema_version: str = "IFC4") -> None:
    """Create a minimal IFC file so the MCP server can start with a clean model."""

    try:
        import ifcopenshell.api
    except ImportError as exc:  # pragma: no cover - dependency issue should stop execution
        raise SystemExit(
            "Could not create a new IFC file because ifcopenshell is not installed. "
            "Install it (pip install ifcopenshell) or create the file manually."
        ) from exc

    directory = os.path.dirname(path)
    if directory and not os.path.exists(directory):
        os.makedirs(directory, exist_ok=True)

    logger.info("Creating blank IFC file at '%s' using schema %s", path, schema_version)

    model = ifcopenshell.api.project.create_file(version=schema_version)
    project = ifcopenshell.api.root.create_entity(
        model,
        ifc_class="IfcProject",
        name="IFC Bonsai Project",
        description="Auto-generated seed file",
    )

    units = [
        ifcopenshell.api.unit.add_si_unit(model, unit_type="LENGTHUNIT", prefix="MILLI"),
        ifcopenshell.api.unit.add_si_unit(model, unit_type="AREAUNIT"),
        ifcopenshell.api.unit.add_si_unit(model, unit_type="VOLUMEUNIT"),
    ]
    ifcopenshell.api.unit.assign_unit(model, units=units)

    model_context = ifcopenshell.api.context.add_context(model, context_type="Model")
    ifcopenshell.api.context.add_context(
        model,
        context_type="Model",
        context_identifier="Body",
        target_view="MODEL_VIEW",
        parent=model_context,
    )
    ifcopenshell.api.context.add_context(
        model,
        context_type="Model",
        context_identifier="Axis",
        target_view="GRAPH_VIEW",
        parent=model_context,
    )

    plan_context = ifcopenshell.api.context.add_context(model, context_type="Plan")
    ifcopenshell.api.context.add_context(
        model,
        context_type="Plan",
        context_identifier="Axis",
        target_view="GRAPH_VIEW",
        parent=plan_context,
    )
    ifcopenshell.api.context.add_context(
        model,
        context_type="Plan",
        context_identifier="Annotation",
        target_view="PLAN_VIEW",
        parent=plan_context,
    )

    site = ifcopenshell.api.root.create_entity(model, ifc_class="IfcSite", name="Default Site")
    building = ifcopenshell.api.root.create_entity(
        model,
        ifc_class="IfcBuilding",
        name="Default Building",
    )
    storey = ifcopenshell.api.root.create_entity(
        model,
        ifc_class="IfcBuildingStorey",
        name="Ground Floor",
        Elevation=0.0,
    )

    ifcopenshell.api.aggregate.assign_object(model, products=[site], relating_object=project)
    ifcopenshell.api.aggregate.assign_object(model, products=[building], relating_object=site)
    ifcopenshell.api.aggregate.assign_object(model, products=[storey], relating_object=building)

    model.write(path)



def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run the IFC Bonsai MCP server and optionally auto-load an IFC file.",
    )
    parser.add_argument(
        "--ifc-file",
        "--ifc_file",
        dest="ifc_file",
        help="Path to an IFC file that should be loaded in Blender before the MCP server starts.",
    )
    parser.add_argument(
        "--ifc-use-relative-path",
        "--ifc_use_relative_path",
        dest="ifc_use_relative_path",
        action="store_true",
        help="Pass use_relative_path=True to the Blender load_ifc_filepath command.",
    )
    parser.add_argument(
        "--ifc-fresh-session",
        "--ifc_fresh_session",
        dest="ifc_fresh_session",
        action="store_true",
        help="Request should_start_fresh_session=True when preloading the IFC file.",
    )
    return parser


def _auto_load_ifc(path: str, use_relative: bool, start_fresh: bool) -> None:
    abs_path = os.path.abspath(path)
    if not os.path.exists(abs_path):
        _create_empty_ifc_file(abs_path)

    logger.info("Auto-loading IFC file '%s' before starting MCP server", abs_path)
    response = _tool_load_ifc(
        ctx=None,
        filepath=abs_path,
        use_relative_path=use_relative,
        start_fresh_session=start_fresh,
    )

    try:
        payload = json.loads(response)
    except json.JSONDecodeError:
        logger.warning("Unexpected response while loading IFC: %s", response)
        return

    if payload.get("error"):
        raise SystemExit(f"Failed to auto-load IFC file: {payload['error']}")

    logger.info("IFC file '%s' loaded successfully", abs_path)


def _parse_args(argv: Sequence[str]) -> Tuple[argparse.Namespace, List[str]]:
    parser = _build_parser()
    return parser.parse_known_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    """Entry point for the blender-mcp package."""

    if argv is None:
        argv_list = list(sys.argv[1:])
        program_name = sys.argv[0]
    else:
        argv_list = list(argv)
        program_name = "ifc-bonsai-mcp"

    parsed, remaining = _parse_args(argv_list)

    if parsed.ifc_file:
        _auto_load_ifc(
            path=parsed.ifc_file,
            use_relative=bool(parsed.ifc_use_relative_path),
            start_fresh=bool(parsed.ifc_fresh_session),
        )

    sys.argv = [program_name, *remaining]

    server_main()


if __name__ == "__main__":
    main()
