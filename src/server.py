"""FastMCP stdio server for Autodesk Robot Structural Analysis Professional."""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path
from typing import Any

# Ensure src/ is on sys.path when invoked directly as python src/server.py
SRC_DIR = str(Path(__file__).resolve().parent)
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from mcp.server.fastmcp import FastMCP
from robot_adapter import RobotAdapter

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    stream=sys.stderr,
)
logger = logging.getLogger("robot-structural-mcp")

mcp = FastMCP("robot-structural-mcp")
adapter = RobotAdapter()


def _parse_json(payload: str | dict | list) -> Any:
    if isinstance(payload, (dict, list)):
        return payload
    return json.loads(payload)


def _ok(data: Any) -> str:
    return json.dumps({"success": True, "data": data}, ensure_ascii=False, indent=2)


def _err(exc: Exception) -> str:
    logger.exception("Tool execution error")
    return json.dumps(
        {"success": False, "error": f"{type(exc).__name__}: {exc}"},
        ensure_ascii=False,
        indent=2,
    )


@mcp.tool()
def manage_session(
    action: str,
    project_type: str = "frame_3d",
    file_path: str | None = None,
    visible: bool = True,
    launch_if_needed: bool = True,
) -> str:
    """Manage Autodesk Robot Structural Analysis session and project files.

    Args:
        action: One of 'connect', 'status', 'new_project', 'open_project',
                'save_project', 'close_project', 'refresh_view'.
        project_type: For 'new_project': 'frame_3d', 'frame_2d', 'shell', 'plate',
                      'building', 'truss_2d', 'truss_3d'.
        file_path: File path (.rtd) for 'open_project' or 'save_project'.
        visible: Show Robot window when connecting/launching.
        launch_if_needed: Launch Robot automatically if not already running.
    """
    try:
        act = action.lower()
        if act == "connect":
            return _ok(adapter.connect(visible=visible, launch_if_needed=launch_if_needed))
        if act == "status":
            return _ok(adapter.status())
        if act == "new_project":
            return _ok(adapter.new_project(project_type=project_type))
        if act == "open_project":
            if not file_path:
                raise ValueError("file_path es obligatorio para open_project.")
            return _ok(adapter.open_project(file_path))
        if act == "save_project":
            return _ok(adapter.save_project(file_path))
        if act == "close_project":
            return _ok(adapter.close_project())
        if act == "refresh_view":
            return _ok(adapter.refresh_view())
        raise ValueError(f"Acción no soportada: {action}")
    except Exception as exc:
        return _err(exc)


@mcp.tool()
def manage_geometry(action: str, payload_json: str = "{}") -> str:
    """Create, list, or delete structural geometry (nodes, bars, slabs/panels).

    All coordinates are in meters (m).

    Args:
        action: One of:
            - 'create_nodes': payload_json = '[{"number":1,"x":0,"y":0,"z":0}, ...]'
            - 'create_bars':  payload_json = '[{"number":1,"start_node":1,"end_node":2,"section":"V20x40","material":"H-25"}, ...]'
            - 'create_panel': payload_json = '{"points":[[0,0,3],[5,0,3],[5,4,3],[0,4,3]],"thickness":"Losa15","material":"H-25","number":1}'
            - 'list_nodes' | 'list_bars' | 'list_panels'
            - 'delete': payload_json = '{"entity_type":"node|bar|panel","numbers":[1,2]}'
        payload_json: JSON string with parameters for the chosen action.
    """
    try:
        act = action.lower()
        data = _parse_json(payload_json) if payload_json else {}
        if act == "create_nodes":
            items = data if isinstance(data, list) else data.get("nodes", [])
            return _ok(adapter.create_nodes(items))
        if act == "create_bars":
            items = data if isinstance(data, list) else data.get("bars", [])
            return _ok(adapter.create_bars(items))
        if act in ("create_panel", "create_slab"):
            return _ok(
                adapter.create_panel(
                    points=data["points"],
                    thickness=data.get("thickness"),
                    material=data.get("material"),
                    number=data.get("number"),
                )
            )
        if act == "list_nodes":
            return _ok(adapter.list_nodes())
        if act == "list_bars":
            return _ok(adapter.list_bars())
        if act in ("list_panels", "list_slabs"):
            return _ok(adapter.list_panels())
        if act == "delete":
            return _ok(adapter.delete_entities(data["entity_type"], data["numbers"]))
        raise ValueError(f"Acción no soportada: {action}")
    except Exception as exc:
        return _err(exc)


@mcp.tool()
def manage_properties(action: str, payload_json: str = "{}") -> str:
    """Create and assign materials, bar sections, and slab/panel thicknesses.

    Args:
        action: One of:
            - 'create_material': '{"name":"H-25","preset":"H-25"}' or custom
              '{"name":"MiHormigon","material_type":"concrete","e_mpa":23500,"nu":0.2,"gamma_kn_m3":24,"fc_or_fy_mpa":25}'
              Presets CIRSOC: H-20, H-25, H-30, H-35, F-24, F-36.
            - 'create_section':
              Rect:     '{"name":"V20x45","shape":"rect","b_m":0.20,"h_m":0.45,"material":"H-25","element_role":"beam"}'
              Circular: '{"name":"C35","shape":"circ","d_m":0.35,"material":"H-25"}'
              Catalog:  '{"name":"IPE200","shape":"standard","profile_name":"IPE 200","material":"F-24"}'
            - 'create_thickness': '{"name":"Losa15","thickness_m":0.15,"material":"H-25"}'
            - 'assign': '{"target_type":"bar|panel","numbers":[1,2],"label_type":"section|material|thickness","label_name":"V20x45"}'
            - 'list_labels': '{"label_type":"section|material|thickness|support"}'
        payload_json: JSON string with parameters.
    """
    try:
        act = action.lower()
        data = _parse_json(payload_json) if payload_json else {}
        if act == "create_material":
            return _ok(
                adapter.create_material(
                    name=data.get("name", data.get("preset", "H-25")),
                    material_type=data.get("material_type", "concrete"),
                    preset=data.get("preset"),
                    e_mpa=data.get("e_mpa"),
                    nu=data.get("nu"),
                    gamma_kn_m3=data.get("gamma_kn_m3"),
                    fc_or_fy_mpa=data.get("fc_or_fy_mpa"),
                )
            )
        if act == "create_section":
            return _ok(
                adapter.create_section(
                    name=data["name"],
                    shape=data.get("shape", "rect"),
                    b_m=data.get("b_m"),
                    h_m=data.get("h_m"),
                    d_m=data.get("d_m"),
                    profile_name=data.get("profile_name"),
                    material=data.get("material"),
                    element_role=data.get("element_role", "beam"),
                )
            )
        if act == "create_thickness":
            return _ok(
                adapter.create_thickness(
                    name=data["name"],
                    thickness_m=data["thickness_m"],
                    material=data.get("material"),
                )
            )
        if act == "assign":
            return _ok(
                adapter.assign_label(
                    target_type=data["target_type"],
                    numbers=data["numbers"],
                    label_type=data["label_type"],
                    label_name=data["label_name"],
                )
            )
        if act == "list_labels":
            return _ok(adapter.list_labels(data.get("label_type", "section")))
        raise ValueError(f"Acción no soportada: {action}")
    except Exception as exc:
        return _err(exc)


@mcp.tool()
def manage_supports(action: str, payload_json: str = "{}") -> str:
    """Create, assign, and list nodal supports.

    Args:
        action: One of:
            - 'create': '{"name":"Empotrado","preset":"fixed"}' or custom DOFs
              '{"name":"ApoyoElastico","ux":true,"uy":true,"uz":false,"kz_kn_m":50000}'
              Presets: fixed/empotrado, pinned/articulado, roller_z/movil_z.
            - 'assign': '{"nodes":[1,2,3,4],"support_name":"Empotrado"}'
            - 'list'
        payload_json: JSON string with parameters.
    """
    try:
        act = action.lower()
        data = _parse_json(payload_json) if payload_json else {}
        if act == "create":
            return _ok(
                adapter.create_support(
                    name=data["name"],
                    preset=data.get("preset"),
                    ux=data.get("ux", True),
                    uy=data.get("uy", True),
                    uz=data.get("uz", True),
                    rx=data.get("rx", False),
                    ry=data.get("ry", False),
                    rz=data.get("rz", False),
                    kx_kn_m=data.get("kx_kn_m"),
                    ky_kn_m=data.get("ky_kn_m"),
                    kz_kn_m=data.get("kz_kn_m"),
                )
            )
        if act == "assign":
            return _ok(
                adapter.assign_label(
                    target_type="node",
                    numbers=data["nodes"],
                    label_type="support",
                    label_name=data["support_name"],
                )
            )
        if act == "list":
            return _ok(adapter.list_labels("support"))
        raise ValueError(f"Acción no soportada: {action}")
    except Exception as exc:
        return _err(exc)


@mcp.tool()
def manage_loads(action: str, payload_json: str = "{}") -> str:
    """Create load cases, apply loads (kN, kN·m, kN/m, kN/m²), and generate combinations (including CIRSOC 201).

    Args:
        action: One of:
            - 'create_case': '{"name":"D - Peso Propio","nature":"permanent","number":1}'
              Natures: permanent/dead, live/exploitation, wind, snow, seismic, temperature.
            - 'add_self_weight': '{"case_number":1,"direction":"Z","factor":-1.0}'
            - 'add_nodal_force': '{"case_number":2,"nodes":[3,4],"fx_kn":0,"fy_kn":0,"fz_kn":-25,"mx_knm":0,"my_knm":0,"mz_knm":0}'
            - 'add_bar_uniform': '{"case_number":2,"bars":[1,2],"px_kn_m":0,"py_kn_m":0,"pz_kn_m":-12.5,"local":false}'
            - 'add_bar_point': '{"case_number":2,"bars":[1],"x":0.5,"relative":true,"fz_kn":-15}'
            - 'add_panel_uniform': '{"case_number":2,"panels":[1],"pz_kn_m2":-2.0,"local":false}'
            - 'create_combination': '{"name":"ULS 1.2D+1.6L","comb_type":"ULS","factors":[{"case_number":1,"factor":1.2},{"case_number":2,"factor":1.6}]}'
            - 'create_cirsoc_combinations': '{"d_case":1,"l_case":2,"lr_case":null,"w_case":null,"e_case":null}'
            - 'list_cases'
        payload_json: JSON string with parameters.
    """
    try:
        act = action.lower()
        data = _parse_json(payload_json) if payload_json else {}
        if act == "create_case":
            return _ok(
                adapter.create_load_case(
                    name=data["name"],
                    nature=data.get("nature", "permanent"),
                    number=data.get("number"),
                )
            )
        if act == "add_self_weight":
            return _ok(
                adapter.add_self_weight(
                    case_number=data["case_number"],
                    direction=data.get("direction", "Z"),
                    factor=data.get("factor", -1.0),
                    entire_structure=data.get("entire_structure", True),
                )
            )
        if act == "add_nodal_force":
            return _ok(
                adapter.add_nodal_force(
                    case_number=data["case_number"],
                    nodes=data["nodes"],
                    fx_kn=data.get("fx_kn", 0.0),
                    fy_kn=data.get("fy_kn", 0.0),
                    fz_kn=data.get("fz_kn", 0.0),
                    mx_knm=data.get("mx_knm", 0.0),
                    my_knm=data.get("my_knm", 0.0),
                    mz_knm=data.get("mz_knm", 0.0),
                )
            )
        if act == "add_bar_uniform":
            return _ok(
                adapter.add_bar_uniform_load(
                    case_number=data["case_number"],
                    bars=data["bars"],
                    px_kn_m=data.get("px_kn_m", 0.0),
                    py_kn_m=data.get("py_kn_m", 0.0),
                    pz_kn_m=data.get("pz_kn_m", 0.0),
                    local=data.get("local", False),
                )
            )
        if act == "add_bar_point":
            return _ok(
                adapter.add_bar_point_load(
                    case_number=data["case_number"],
                    bars=data["bars"],
                    x=data.get("x", 0.5),
                    relative=data.get("relative", True),
                    fx_kn=data.get("fx_kn", 0.0),
                    fy_kn=data.get("fy_kn", 0.0),
                    fz_kn=data.get("fz_kn", 0.0),
                    mx_knm=data.get("mx_knm", 0.0),
                    my_knm=data.get("my_knm", 0.0),
                    mz_knm=data.get("mz_knm", 0.0),
                )
            )
        if act == "add_panel_uniform":
            return _ok(
                adapter.add_panel_uniform_load(
                    case_number=data["case_number"],
                    panels=data["panels"],
                    px_kn_m2=data.get("px_kn_m2", 0.0),
                    py_kn_m2=data.get("py_kn_m2", 0.0),
                    pz_kn_m2=data.get("pz_kn_m2", 0.0),
                    local=data.get("local", False),
                )
            )
        if act == "create_combination":
            return _ok(
                adapter.create_combination(
                    name=data["name"],
                    factors=data["factors"],
                    comb_type=data.get("comb_type", "ULS"),
                    number=data.get("number"),
                )
            )
        if act == "create_cirsoc_combinations":
            return _ok(
                adapter.create_cirsoc_combinations(
                    d_case=data["d_case"],
                    l_case=data.get("l_case"),
                    lr_case=data.get("lr_case"),
                    w_case=data.get("w_case"),
                    e_case=data.get("e_case"),
                )
            )
        if act == "list_cases":
            return _ok(adapter.list_load_cases())
        raise ValueError(f"Acción no soportada: {action}")
    except Exception as exc:
        return _err(exc)


@mcp.tool()
def run_analysis(generate_mesh: bool = True) -> str:
    """Run structural finite-element calculation in Robot Structural Analysis.

    Args:
        generate_mesh: Automatically mesh panels/slabs before running calculation.
    """
    try:
        return _ok(adapter.calculate(generate_mesh=generate_mesh))
    except Exception as exc:
        return _err(exc)


@mcp.tool()
def get_results(action: str, payload_json: str = "{}") -> str:
    """Read structural analysis results: bar internal forces, deflections, nodal displacements, and support reactions.

    Returned units: Forces in kN, Moments in kN·m, Displacements/Deflections in mm, Rotations in mrad.

    Args:
        action: One of:
            - 'bar_forces': '{"bars":[1,2],"case_number":3,"n_points":5}'
              Returns FX (axial), FY/FZ (shear), MX (torsion), MY/MZ (bending moments) + max envelope.
            - 'bar_deflections': '{"bars":[1,2],"case_number":4,"n_points":5}'
              Returns UX, UY, UZ in mm + max deflection.
            - 'node_displacements': '{"nodes":[3,4],"case_number":4}'
              Returns UX, UY, UZ (mm) and RX, RY, RZ (mrad).
            - 'reactions': '{"case_number":3,"nodes":[1,2]}' (omit 'nodes' to read all supported nodes + sum check).
        payload_json: JSON string with parameters.
    """
    try:
        act = action.lower()
        data = _parse_json(payload_json) if payload_json else {}
        if act == "bar_forces":
            return _ok(
                adapter.get_bar_forces(
                    bars=data["bars"],
                    case_number=data["case_number"],
                    n_points=data.get("n_points", 5),
                )
            )
        if act == "bar_deflections":
            return _ok(
                adapter.get_bar_deflections(
                    bars=data["bars"],
                    case_number=data["case_number"],
                    n_points=data.get("n_points", 5),
                )
            )
        if act == "node_displacements":
            return _ok(
                adapter.get_node_displacements(
                    nodes=data["nodes"],
                    case_number=data["case_number"],
                )
            )
        if act == "reactions":
            return _ok(
                adapter.get_reactions(
                    nodes=data.get("nodes"),
                    case_number=data["case_number"],
                )
            )
        raise ValueError(f"Acción no soportada: {action}")
    except Exception as exc:
        return _err(exc)


if __name__ == "__main__":
    logger.info("Starting robot-structural-mcp server (stdio)...")
    mcp.run(transport="stdio")
