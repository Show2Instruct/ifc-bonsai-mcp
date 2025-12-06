# open_ifc.py
import argparse
import subprocess
import sys
import os


def find_blender():
    return r"C:\Program Files\Blender Foundation\Blender 4.4\blender.exe"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ifc_file", required=True, help="Path to IFC file")
    parser.add_argument(
        "--addon-module",
        default="blender_addon",
        help="Name of the installed Blender add-on module that exposes the MCP server",
    )
    parser.add_argument(
        "--port",
        default=9876,
        type=int,
        help="Port that the Blender MCP server should listen on",
    )
    args = parser.parse_args()

    ifc_file = os.path.abspath(args.ifc_file)

    if not os.path.exists(ifc_file):
        print(f"ERROR: IFC file not found: {ifc_file}")
        sys.exit(1)

    blender = find_blender()
    if blender is None:
        print("ERROR: Blender not found in PATH.")
        print("Either add Blender to PATH or hard-code the path in this script.")
        blender = r'C:\Program Files\Blender Foundation\Blender 4.2\blender.exe'
        sys.exit(1)

    ifc_literal = repr(ifc_file)
    addon_literal = repr(args.addon_module)
    port_literal = args.port

    blender_py = f"""
import bpy
import addon_utils
import importlib
print("[INFO] Loading IFC: {ifc_literal}")
ADDON_MODULE = {addon_literal}
PORT = {port_literal}

try:
    addon_utils.enable(ADDON_MODULE, default_set=True, persistent=True)
    print(f"[INFO] Enabled add-on: {{ADDON_MODULE}}");
except Exception as addon_err:
    print(f"[ERROR] Failed to enable add-on {{ADDON_MODULE}}: {{addon_err}}");
    raise

addon = importlib.import_module(ADDON_MODULE)
core = getattr(addon, "core", None)
if core is None:
    raise RuntimeError(f"Add-on {{ADDON_MODULE}} does not expose a core module")

server = core.create_server_instance(port=PORT)
server.start()
bpy.context.scene.blendermcp_port = PORT
bpy.context.scene.blendermcp_server_running = True
print(f"[INFO] Blender MCP server running on port {{PORT}}")

res = bpy.ops.bim.load_project(
    filepath={ifc_literal},
    use_relative_path=False,
    should_start_fresh_session=True,
)
print("[INFO] Result:", res)
"""

    cmd = [
        blender,
        "--python-expr",
        blender_py,
    ]

    print("[INFO] Starting Blender UI and loading IFC...")
    print(" ".join(cmd))

    subprocess.Popen(cmd)

    print("[INFO] Command sent. Blender should open with the IFC loaded.")


if __name__ == "__main__":
    main()
