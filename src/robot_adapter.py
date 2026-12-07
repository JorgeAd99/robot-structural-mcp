"""COM adapter for Autodesk Robot Structural Analysis Professional (RobotOM).

All RobotOM internal values are in SI base units:
  - Length: m
  - Force: N (converted from/to kN at the MCP API boundary)
  - Moment: N·m (converted from/to kN·m)
  - Distributed bar load: N/m (converted from/to kN/m)
  - Surface load: N/m² (converted from/to kN/m²)
  - Displacements / deflections: m (returned in mm)
  - Rotations: rad (returned in mrad)
  - Stress / Young's modulus: Pa (accepted in MPa or Pa)
"""

from __future__ import annotations

import logging
import time
from typing import Any

import pythoncom
import win32com.client

from constants import (
    CASE_NATURES,
    CIRSOC_MATERIALS,
    COMBINATION_TYPES,
    I_BFCRV_CX,
    I_BFCRV_CY,
    I_BFCRV_CZ,
    I_BFCRV_FX,
    I_BFCRV_FY,
    I_BFCRV_FZ,
    I_BFCRV_RELATIVE,
    I_BFCRV_X,
    I_BSDV_BF,
    I_BSDV_D,
    I_BSST_CONCR_BEAM_RECT,
    I_BSST_CONCR_COL_R,
    I_BSST_USER_CIRC_FILLED,
    I_BSST_USER_RECT,
    I_BST_NS_RECT,
    I_BST_STANDARD,
    I_BURV_LOCAL,
    I_BURV_PX,
    I_BURV_PY,
    I_BURV_PZ,
    I_CAT_STATIC_LINEAR,
    I_CT_POINTS_ARRAY,
    I_DRV_COEFF,
    I_DRV_ENTIRE_STRUCTURE,
    I_DRV_X,
    I_DRV_Y,
    I_DRV_Z,
    I_LRT_BAR_FORCE_CONCENTRATED,
    I_LRT_BAR_UNIFORM,
    I_LRT_DEAD,
    I_LRT_NODE_FORCE,
    I_LRT_UNIFORM,
    I_LT_BAR_SECTION,
    I_LT_MATERIAL,
    I_LT_PANEL_THICKNESS,
    I_LT_SUPPORT,
    I_NFRV_CX,
    I_NFRV_CY,
    I_NFRV_CZ,
    I_NFRV_FX,
    I_NFRV_FY,
    I_NFRV_FZ,
    I_OT_BAR,
    I_OT_NODE,
    I_OT_PANEL,
    I_THT_CONSTANT,
    I_TT_HOMOGENEOUS,
    I_URV_LOCAL_SYSTEM,
    I_URV_PX,
    I_URV_PY,
    I_URV_PZ,
    MATERIAL_TYPES,
    PROJECT_TYPES,
    SUPPORT_PRESETS,
)

logger = logging.getLogger("robot-structural-mcp")


class RobotAdapter:
    """Wrapper around Autodesk Robot Structural Analysis COM API."""

    def __init__(self) -> None:
        self._app: Any = None

    # ------------------------------------------------------------------
    # Connection & Session
    # ------------------------------------------------------------------
    def connect(self, visible: bool = True, launch_if_needed: bool = True) -> dict[str, Any]:
        """Connect to a running Robot instance or launch a new one."""
        pythoncom.CoInitialize()
        attached = False
        try:
            self._app = win32com.client.GetActiveObject("Robot.Application")
            attached = True
        except Exception:
            if not launch_if_needed:
                raise RuntimeError(
                    "Autodesk Robot Structural Analysis no está abierto. "
                    "Abrilo primero o llamá connect con launch_if_needed=True."
                )
            self._app = win32com.client.Dispatch("Robot.Application")
            attached = False

        try:
            self._app.Visible = 1 if visible else 0
            self._app.Interactive = 1
        except Exception:
            pass

        return {
            "connected": True,
            "attached_to_existing": attached,
            "status": self.status(),
        }

    def _ensure_app(self) -> Any:
        if self._app is None:
            self.connect(visible=True, launch_if_needed=True)
        return self._app

    def _ensure_project(self) -> Any:
        app = self._ensure_app()
        proj = app.Project
        if proj is None or not proj.IsActive:
            proj.New(PROJECT_TYPES["frame_3d"])
        return proj

    def status(self) -> dict[str, Any]:
        if self._app is None:
            return {"connected": False}
        try:
            proj = self._app.Project
            active = bool(proj.IsActive) if proj is not None else False
            info: dict[str, Any] = {
                "connected": True,
                "project_active": active,
            }
            if active:
                struct = proj.Structure
                info.update(
                    {
                        "project_name": str(proj.FileName or "(Sin guardar)"),
                        "nodes_count": int(struct.Nodes.GetAll().Count),
                        "bars_count": int(struct.Bars.GetAll().Count),
                        "panels_count": int(struct.Objects.GetAll().Count),
                        "cases_count": int(struct.Cases.GetAll().Count),
                    }
                )
            return info
        except Exception as exc:
            self._app = None
            return {"connected": False, "error": str(exc)}

    def new_project(self, project_type: str = "frame_3d") -> dict[str, Any]:
        app = self._ensure_app()
        pt = PROJECT_TYPES.get(project_type.lower())
        if pt is None:
            raise ValueError(
                f"project_type inválido '{project_type}'. "
                f"Opciones: {list(PROJECT_TYPES.keys())}"
            )
        app.Project.New(pt)
        return {"created": True, "project_type": project_type, "status": self.status()}

    def open_project(self, file_path: str) -> dict[str, Any]:
        app = self._ensure_app()
        app.Project.Open(file_path)
        return {"opened": True, "file_path": file_path, "status": self.status()}

    def save_project(self, file_path: str | None = None) -> dict[str, Any]:
        proj = self._ensure_project()
        if file_path:
            proj.SaveAs(file_path)
        else:
            proj.Save()
        return {"saved": True, "file_path": str(proj.FileName)}

    def close_project(self) -> dict[str, Any]:
        app = self._ensure_app()
        app.Project.Close()
        return {"closed": True}

    def refresh_view(self) -> dict[str, Any]:
        app = self._ensure_app()
        try:
            app.Project.ViewMngr.Refresh()
        except Exception:
            pass
        return {"refreshed": True}

    # ------------------------------------------------------------------
    # Geometry: Nodes, Bars, Panels (Slabs / Walls)
    # ------------------------------------------------------------------
    def create_nodes(self, nodes: list[dict[str, Any]]) -> dict[str, Any]:
        proj = self._ensure_project()
        ns = proj.Structure.Nodes
        created: list[dict[str, Any]] = []
        for item in nodes:
            num = int(item["number"]) if item.get("number") is not None else int(ns.FreeNumber)
            x = float(item.get("x", 0.0))
            y = float(item.get("y", 0.0))
            z = float(item.get("z", 0.0))
            ns.Create(num, x, y, z)
            created.append({"number": num, "x": x, "y": y, "z": z})
        return {"created_count": len(created), "nodes": created}

    def create_bars(self, bars: list[dict[str, Any]]) -> dict[str, Any]:
        proj = self._ensure_project()
        bs = proj.Structure.Bars
        created: list[dict[str, Any]] = []
        for item in bars:
            num = int(item["number"]) if item.get("number") is not None else int(bs.FreeNumber)
            n1 = int(item["start_node"])
            n2 = int(item["end_node"])
            bs.Create(num, n1, n2)
            bar_obj = bs.Get(num)
            if item.get("section"):
                bar_obj.SetLabel(I_LT_BAR_SECTION, str(item["section"]))
            if item.get("material"):
                bar_obj.SetLabel(I_LT_MATERIAL, str(item["material"]))
            created.append(
                {
                    "number": num,
                    "start_node": n1,
                    "end_node": n2,
                    "section": item.get("section"),
                    "material": item.get("material"),
                }
            )
        return {"created_count": len(created), "bars": created}

    def create_panel(
        self,
        points: list[list[float]],
        thickness: str | None = None,
        material: str | None = None,
        number: int | None = None,
    ) -> dict[str, Any]:
        """Create a slab/wall panel from a closed 3D polygon of [x, y, z] points."""
        if len(points) < 3:
            raise ValueError("Una losa/panel requiere al menos 3 puntos [x, y, z].")
        proj = self._ensure_project()
        struct = proj.Structure
        objs = struct.Objects
        num = int(number) if number is not None else int(objs.FreeNumber)

        pts_array = self._app.CmpntFactory.Create(I_CT_POINTS_ARRAY)
        pts_array.SetSize(len(points))
        for idx, pt in enumerate(points, start=1):
            x = float(pt[0])
            y = float(pt[1])
            z = float(pt[2]) if len(pt) > 2 else 0.0
            pts_array.Set(idx, x, y, z)

        objs.CreateContour(num, pts_array)
        panel = objs.Get(num)
        panel.Initialize()
        panel.Main.Attribs.Meshed = 1
        if thickness:
            panel.SetLabel(I_LT_PANEL_THICKNESS, str(thickness))
        if material:
            panel.SetLabel(I_LT_MATERIAL, str(material))
        panel.Update()

        return {
            "number": num,
            "vertices": len(points),
            "thickness": thickness,
            "material": material,
        }

    def list_nodes(self) -> dict[str, Any]:
        proj = self._ensure_project()
        col = proj.Structure.Nodes.GetAll()
        items = []
        for i in range(1, col.Count + 1):
            n = col.Get(i)
            sup = n.GetLabelName(I_LT_SUPPORT) if n.HasLabel(I_LT_SUPPORT) else None
            items.append(
                {
                    "number": int(n.Number),
                    "x": round(float(n.X), 4),
                    "y": round(float(n.Y), 4),
                    "z": round(float(n.Z), 4),
                    "support": sup,
                }
            )
        return {"count": len(items), "nodes": items}

    def list_bars(self) -> dict[str, Any]:
        proj = self._ensure_project()
        col = proj.Structure.Bars.GetAll()
        items = []
        for i in range(1, col.Count + 1):
            b = col.Get(i)
            sec = b.GetLabelName(I_LT_BAR_SECTION) if b.HasLabel(I_LT_BAR_SECTION) else None
            mat = b.GetLabelName(I_LT_MATERIAL) if b.HasLabel(I_LT_MATERIAL) else None
            items.append(
                {
                    "number": int(b.Number),
                    "start_node": int(b.StartNode),
                    "end_node": int(b.EndNode),
                    "length_m": round(float(b.Length), 4),
                    "section": sec,
                    "material": mat,
                }
            )
        return {"count": len(items), "bars": items}

    def list_panels(self) -> dict[str, Any]:
        proj = self._ensure_project()
        col = proj.Structure.Objects.GetAll()
        items = []
        for i in range(1, col.Count + 1):
            p = col.Get(i)
            th = p.GetLabelName(I_LT_PANEL_THICKNESS) if p.HasLabel(I_LT_PANEL_THICKNESS) else None
            mat = p.GetLabelName(I_LT_MATERIAL) if p.HasLabel(I_LT_MATERIAL) else None
            items.append(
                {
                    "number": int(p.Number),
                    "thickness": th,
                    "material": mat,
                }
            )
        return {"count": len(items), "panels": items}

    def delete_entities(self, entity_type: str, numbers: list[int]) -> dict[str, Any]:
        proj = self._ensure_project()
        struct = proj.Structure
        et = entity_type.lower()
        if et == "node":
            srv = struct.Nodes
        elif et == "bar":
            srv = struct.Bars
        elif et in ("panel", "slab", "losa"):
            srv = struct.Objects
        else:
            raise ValueError(f"entity_type inválido: {entity_type}")
        for num in numbers:
            srv.Delete(int(num))
        return {"deleted_type": et, "deleted_numbers": numbers}

    # ------------------------------------------------------------------
    # Properties: Materials, Sections, Thicknesses
    # ------------------------------------------------------------------
    def create_material(
        self,
        name: str,
        material_type: str = "concrete",
        preset: str | None = None,
        e_mpa: float | None = None,
        nu: float | None = None,
        gamma_kn_m3: float | None = None,
        fc_or_fy_mpa: float | None = None,
    ) -> dict[str, Any]:
        """Create a material label (or use a CIRSOC 201/301 preset like H-25, H-30, F-24)."""
        proj = self._ensure_project()
        labels = proj.Structure.Labels

        if preset:
            key = preset.upper()
            if key not in CIRSOC_MATERIALS:
                raise ValueError(
                    f"Preset '{preset}' desconocido. Disponibles: {list(CIRSOC_MATERIALS.keys())}"
                )
            p = CIRSOC_MATERIALS[key]
            mat_name = name or key
            mtype_id = MATERIAL_TYPES[p["type"]]
            e_pa = p["E"]
            nu_val = p["nu"]
            gamma_val = p["gamma"]
            re_pa = p.get("fck", p.get("fy", 25e6))
        else:
            mat_name = name
            mtype_id = MATERIAL_TYPES.get(material_type.lower(), 2)
            e_pa = float(e_mpa) * 1e6 if e_mpa is not None else (23500e6 if mtype_id == 2 else 200000e6)
            nu_val = float(nu) if nu is not None else (0.2 if mtype_id == 2 else 0.3)
            gamma_val = float(gamma_kn_m3) * 1000.0 if gamma_kn_m3 is not None else (24000.0 if mtype_id == 2 else 78500.0)
            re_pa = float(fc_or_fy_mpa) * 1e6 if fc_or_fy_mpa is not None else (25e6 if mtype_id == 2 else 235e6)

        lbl = labels.Create(I_LT_MATERIAL, mat_name)
        data = lbl.Data
        data.Type = mtype_id
        data.Name = mat_name
        data.E = e_pa
        data.NU = nu_val
        data.RO = gamma_val
        data.Kirchoff = e_pa / (2.0 * (1.0 + nu_val))
        data.RE = re_pa
        labels.Store(lbl)

        return {
            "name": mat_name,
            "E_MPa": round(e_pa / 1e6, 2),
            "nu": nu_val,
            "gamma_kN_m3": round(gamma_val / 1000.0, 2),
            "fck_or_fy_MPa": round(re_pa / 1e6, 2),
        }

    def create_section(
        self,
        name: str,
        shape: str = "rect",
        b_m: float | None = None,
        h_m: float | None = None,
        d_m: float | None = None,
        profile_name: str | None = None,
        material: str | None = None,
        element_role: str = "beam",
    ) -> dict[str, Any]:
        """Create a bar section: rectangular (b_m, h_m), circular (d_m), or standard catalog profile."""
        proj = self._ensure_project()
        labels = proj.Structure.Labels
        lbl = labels.Create(I_LT_BAR_SECTION, name)
        data = lbl.Data

        sh = shape.lower()
        if sh == "standard":
            if not profile_name:
                raise ValueError("Para shape='standard' debés indicar profile_name (ej. 'IPE 200').")
            data.Type = I_BST_STANDARD
            data.LoadFromDBase(profile_name)
        elif sh in ("rect", "rectangular"):
            if b_m is None or h_m is None:
                raise ValueError("Para sección rectangular debés indicar b_m y h_m en metros.")
            data.Type = I_BST_NS_RECT
            if element_role.lower() in ("column", "columna"):
                data.ShapeType = I_BSST_CONCR_COL_R
            elif element_role.lower() in ("beam", "viga"):
                data.ShapeType = I_BSST_CONCR_BEAM_RECT
            else:
                data.ShapeType = I_BSST_USER_RECT
            nonstd = data.CreateNonstd(0)
            nonstd.SetValue(I_BSDV_BF, float(b_m))
            nonstd.SetValue(I_BSDV_D, float(h_m))
            data.CalcNonstdGeometry()
        elif sh in ("circ", "circular"):
            if d_m is None:
                raise ValueError("Para sección circular debés indicar d_m (diámetro en metros).")
            data.Type = I_BST_NS_RECT
            data.ShapeType = I_BSST_USER_CIRC_FILLED
            nonstd = data.CreateNonstd(0)
            nonstd.SetValue(I_BSDV_D, float(d_m))
            data.CalcNonstdGeometry()
        else:
            raise ValueError(f"shape '{shape}' no soportado. Usar: 'rect', 'circ' o 'standard'.")

        if material:
            data.MaterialName = str(material)

        labels.Store(lbl)
        return {
            "name": name,
            "shape": sh,
            "b_m": b_m,
            "h_m": h_m,
            "d_m": d_m,
            "profile_name": profile_name,
            "material": material,
        }

    def create_thickness(
        self,
        name: str,
        thickness_m: float,
        material: str | None = None,
    ) -> dict[str, Any]:
        """Create a homogeneous constant panel/slab thickness label."""
        proj = self._ensure_project()
        labels = proj.Structure.Labels
        lbl = labels.Create(I_LT_PANEL_THICKNESS, name)
        data = lbl.Data
        data.ThicknessType = I_TT_HOMOGENEOUS
        if material:
            data.MaterialName = str(material)
        homo = data.Data
        homo.Type = I_THT_CONSTANT
        homo.ThickConst = float(thickness_m)
        labels.Store(lbl)
        return {"name": name, "thickness_m": float(thickness_m), "material": material}

    def assign_label(self, target_type: str, numbers: list[int], label_type: str, label_name: str) -> dict[str, Any]:
        proj = self._ensure_project()
        struct = proj.Structure
        lt_map = {
            "section": I_LT_BAR_SECTION,
            "material": I_LT_MATERIAL,
            "thickness": I_LT_PANEL_THICKNESS,
            "support": I_LT_SUPPORT,
        }
        lt = lt_map.get(label_type.lower())
        if lt is None:
            raise ValueError(f"label_type inválido: {label_type}")

        tt = target_type.lower()
        if tt == "node":
            srv = struct.Nodes
        elif tt == "bar":
            srv = struct.Bars
        elif tt in ("panel", "slab", "losa"):
            srv = struct.Objects
        else:
            raise ValueError(f"target_type inválido: {target_type}")

        for num in numbers:
            obj = srv.Get(int(num))
            obj.SetLabel(lt, str(label_name))
        return {
            "assigned": True,
            "target_type": tt,
            "numbers": numbers,
            "label_type": label_type,
            "label_name": label_name,
        }

    def list_labels(self, label_type: str) -> dict[str, Any]:
        proj = self._ensure_project()
        lt_map = {
            "section": I_LT_BAR_SECTION,
            "material": I_LT_MATERIAL,
            "thickness": I_LT_PANEL_THICKNESS,
            "support": I_LT_SUPPORT,
        }
        lt = lt_map.get(label_type.lower())
        if lt is None:
            raise ValueError(f"label_type inválido '{label_type}'. Opciones: {list(lt_map.keys())}")
        names_col = proj.Structure.Labels.GetAvailableNames(lt)
        names = [str(names_col.Get(i)) for i in range(1, names_col.Count + 1)]
        return {"label_type": label_type, "count": len(names), "names": names}

    # ------------------------------------------------------------------
    # Supports
    # ------------------------------------------------------------------
    def create_support(
        self,
        name: str,
        preset: str | None = None,
        ux: bool = True,
        uy: bool = True,
        uz: bool = True,
        rx: bool = False,
        ry: bool = False,
        rz: bool = False,
        kx_kn_m: float | None = None,
        ky_kn_m: float | None = None,
        kz_kn_m: float | None = None,
    ) -> dict[str, Any]:
        proj = self._ensure_project()
        labels = proj.Structure.Labels
        if preset:
            p = SUPPORT_PRESETS.get(preset.lower())
            if p is None:
                raise ValueError(f"Preset '{preset}' inválido. Opciones: {list(SUPPORT_PRESETS.keys())}")
            ux, uy, uz, rx, ry, rz = p["ux"], p["uy"], p["uz"], p["rx"], p["ry"], p["rz"]

        lbl = labels.Create(I_LT_SUPPORT, name)
        data = lbl.Data
        data.UX = 1 if ux else 0
        data.UY = 1 if uy else 0
        data.UZ = 1 if uz else 0
        data.RX = 1 if rx else 0
        data.RY = 1 if ry else 0
        data.RZ = 1 if rz else 0
        if kx_kn_m is not None:
            data.UX = 0
            data.KX = float(kx_kn_m) * 1000.0
        if ky_kn_m is not None:
            data.UY = 0
            data.KY = float(ky_kn_m) * 1000.0
        if kz_kn_m is not None:
            data.UZ = 0
            data.KZ = float(kz_kn_m) * 1000.0

        labels.Store(lbl)
        return {
            "name": name,
            "ux": ux,
            "uy": uy,
            "uz": uz,
            "rx": rx,
            "ry": ry,
            "rz": rz,
        }

    # ------------------------------------------------------------------
    # Load Cases, Loads & CIRSOC Combinations
    # ------------------------------------------------------------------
    def create_load_case(
        self,
        name: str,
        nature: str = "permanent",
        number: int | None = None,
    ) -> dict[str, Any]:
        proj = self._ensure_project()
        cases = proj.Structure.Cases
        num = int(number) if number is not None else int(cases.FreeNumber)
        nat = CASE_NATURES.get(nature.lower())
        if nat is None:
            raise ValueError(f"nature inválida '{nature}'. Opciones: {list(CASE_NATURES.keys())}")
        cases.CreateSimple(num, name, nat, I_CAT_STATIC_LINEAR)
        return {"number": num, "name": name, "nature": nature}

    def add_self_weight(
        self,
        case_number: int,
        direction: str = "Z",
        factor: float = -1.0,
        entire_structure: bool = True,
    ) -> dict[str, Any]:
        proj = self._ensure_project()
        case = proj.Structure.Cases.Get(int(case_number))
        idx = case.Records.New(I_LRT_DEAD)
        rec = case.Records.Get(idx)
        d = direction.upper()
        rec.SetValue(I_DRV_X, 1.0 if d == "X" else 0.0)
        rec.SetValue(I_DRV_Y, 1.0 if d == "Y" else 0.0)
        rec.SetValue(I_DRV_Z, 1.0 if d == "Z" else 0.0)
        rec.SetValue(I_DRV_COEFF, float(factor))
        rec.SetValue(I_DRV_ENTIRE_STRUCTURE, 1 if entire_structure else 0)
        return {"case_number": case_number, "direction": d, "factor": factor}

    def add_nodal_force(
        self,
        case_number: int,
        nodes: list[int],
        fx_kn: float = 0.0,
        fy_kn: float = 0.0,
        fz_kn: float = 0.0,
        mx_knm: float = 0.0,
        my_knm: float = 0.0,
        mz_knm: float = 0.0,
    ) -> dict[str, Any]:
        proj = self._ensure_project()
        case = proj.Structure.Cases.Get(int(case_number))
        idx = case.Records.New(I_LRT_NODE_FORCE)
        rec = case.Records.Get(idx)
        rec.Objects.FromText(" ".join(str(int(n)) for n in nodes))
        rec.SetValue(I_NFRV_FX, float(fx_kn) * 1000.0)
        rec.SetValue(I_NFRV_FY, float(fy_kn) * 1000.0)
        rec.SetValue(I_NFRV_FZ, float(fz_kn) * 1000.0)
        rec.SetValue(I_NFRV_CX, float(mx_knm) * 1000.0)
        rec.SetValue(I_NFRV_CY, float(my_knm) * 1000.0)
        rec.SetValue(I_NFRV_CZ, float(mz_knm) * 1000.0)
        return {"case_number": case_number, "nodes": nodes, "fz_kn": fz_kn}

    def add_bar_uniform_load(
        self,
        case_number: int,
        bars: list[int],
        px_kn_m: float = 0.0,
        py_kn_m: float = 0.0,
        pz_kn_m: float = 0.0,
        local: bool = False,
    ) -> dict[str, Any]:
        proj = self._ensure_project()
        case = proj.Structure.Cases.Get(int(case_number))
        idx = case.Records.New(I_LRT_BAR_UNIFORM)
        rec = case.Records.Get(idx)
        rec.Objects.FromText(" ".join(str(int(b)) for b in bars))
        rec.SetValue(I_BURV_PX, float(px_kn_m) * 1000.0)
        rec.SetValue(I_BURV_PY, float(py_kn_m) * 1000.0)
        rec.SetValue(I_BURV_PZ, float(pz_kn_m) * 1000.0)
        rec.SetValue(I_BURV_LOCAL, 1 if local else 0)
        return {"case_number": case_number, "bars": bars, "pz_kn_m": pz_kn_m}

    def add_bar_point_load(
        self,
        case_number: int,
        bars: list[int],
        x: float = 0.5,
        relative: bool = True,
        fx_kn: float = 0.0,
        fy_kn: float = 0.0,
        fz_kn: float = 0.0,
        mx_knm: float = 0.0,
        my_knm: float = 0.0,
        mz_knm: float = 0.0,
    ) -> dict[str, Any]:
        proj = self._ensure_project()
        case = proj.Structure.Cases.Get(int(case_number))
        idx = case.Records.New(I_LRT_BAR_FORCE_CONCENTRATED)
        rec = case.Records.Get(idx)
        rec.Objects.FromText(" ".join(str(int(b)) for b in bars))
        rec.SetValue(I_BFCRV_FX, float(fx_kn) * 1000.0)
        rec.SetValue(I_BFCRV_FY, float(fy_kn) * 1000.0)
        rec.SetValue(I_BFCRV_FZ, float(fz_kn) * 1000.0)
        rec.SetValue(I_BFCRV_CX, float(mx_knm) * 1000.0)
        rec.SetValue(I_BFCRV_CY, float(my_knm) * 1000.0)
        rec.SetValue(I_BFCRV_CZ, float(mz_knm) * 1000.0)
        rec.SetValue(I_BFCRV_X, float(x))
        rec.SetValue(I_BFCRV_RELATIVE, 1 if relative else 0)
        return {"case_number": case_number, "bars": bars, "x": x, "fz_kn": fz_kn}

    def add_panel_uniform_load(
        self,
        case_number: int,
        panels: list[int],
        px_kn_m2: float = 0.0,
        py_kn_m2: float = 0.0,
        pz_kn_m2: float = 0.0,
        local: bool = False,
    ) -> dict[str, Any]:
        proj = self._ensure_project()
        case = proj.Structure.Cases.Get(int(case_number))
        idx = case.Records.New(I_LRT_UNIFORM)
        rec = case.Records.Get(idx)
        rec.Objects.FromText(" ".join(str(int(p)) for p in panels))
        rec.SetValue(I_URV_PX, float(px_kn_m2) * 1000.0)
        rec.SetValue(I_URV_PY, float(py_kn_m2) * 1000.0)
        rec.SetValue(I_URV_PZ, float(pz_kn_m2) * 1000.0)
        rec.SetValue(I_URV_LOCAL_SYSTEM, 1 if local else 0)
        return {"case_number": case_number, "panels": panels, "pz_kn_m2": pz_kn_m2}

    def create_combination(
        self,
        name: str,
        factors: list[dict[str, Any]],
        comb_type: str = "ULS",
        number: int | None = None,
    ) -> dict[str, Any]:
        proj = self._ensure_project()
        cases = proj.Structure.Cases
        num = int(number) if number is not None else int(cases.FreeNumber)
        ct = COMBINATION_TYPES.get(comb_type.lower(), 0)
        comb = cases.CreateCombination(num, name, ct, 0, I_CAT_STATIC_LINEAR)
        for item in factors:
            comb.CaseFactors.New(int(item["case_number"]), float(item["factor"]))
        return {"number": num, "name": name, "comb_type": comb_type, "factors": factors}

    def create_cirsoc_combinations(
        self,
        d_case: int,
        l_case: int | None = None,
        lr_case: int | None = None,
        w_case: int | None = None,
        e_case: int | None = None,
    ) -> dict[str, Any]:
        """Generate standard CIRSOC 201-2005 / CIRSOC 101 ULS & SLS load combinations."""
        created: list[dict[str, Any]] = []

        # ULS 1: 1.4 D
        created.append(
            self.create_combination(
                "CIRSOC ULS1: 1.4D",
                [{"case_number": d_case, "factor": 1.4}],
                "ULS",
            )
        )

        # ULS 2: 1.2 D + 1.6 L (+ 0.5 Lr)
        if l_case is not None:
            f2 = [{"case_number": d_case, "factor": 1.2}, {"case_number": l_case, "factor": 1.6}]
            name2 = "CIRSOC ULS2: 1.2D+1.6L"
            if lr_case is not None:
                f2.append({"case_number": lr_case, "factor": 0.5})
                name2 += "+0.5Lr"
            created.append(self.create_combination(name2, f2, "ULS"))

        # ULS 3: 1.2 D + 1.6 Lr (+ 1.0 L)
        if lr_case is not None:
            f3 = [{"case_number": d_case, "factor": 1.2}, {"case_number": lr_case, "factor": 1.6}]
            name3 = "CIRSOC ULS3: 1.2D+1.6Lr"
            if l_case is not None:
                f3.append({"case_number": l_case, "factor": 1.0})
                name3 += "+1.0L"
            created.append(self.create_combination(name3, f3, "ULS"))

        # ULS 4 & 5: Wind (1.2 D + 1.6 W + 1.0 L; 0.9 D + 1.6 W)
        if w_case is not None:
            f4 = [{"case_number": d_case, "factor": 1.2}, {"case_number": w_case, "factor": 1.6}]
            name4 = "CIRSOC ULS4: 1.2D+1.6W"
            if l_case is not None:
                f4.append({"case_number": l_case, "factor": 1.0})
                name4 += "+1.0L"
            created.append(self.create_combination(name4, f4, "ULS"))
            created.append(
                self.create_combination(
                    "CIRSOC ULS5: 0.9D+1.6W",
                    [{"case_number": d_case, "factor": 0.9}, {"case_number": w_case, "factor": 1.6}],
                    "ULS",
                )
            )

        # ULS 6 & 7: Seismic (1.2 D + 1.0 E + 1.0 L; 0.9 D + 1.0 E)
        if e_case is not None:
            f6 = [{"case_number": d_case, "factor": 1.2}, {"case_number": e_case, "factor": 1.0}]
            name6 = "CIRSOC ULS6: 1.2D+1.0E"
            if l_case is not None:
                f6.append({"case_number": l_case, "factor": 1.0})
                name6 += "+1.0L"
            created.append(self.create_combination(name6, f6, "ULS"))
            created.append(
                self.create_combination(
                    "CIRSOC ULS7: 0.9D+1.0E",
                    [{"case_number": d_case, "factor": 0.9}, {"case_number": e_case, "factor": 1.0}],
                    "ULS",
                )
            )

        # SLS 1: 1.0 D + 1.0 L (Servicio / Flechas)
        if l_case is not None:
            created.append(
                self.create_combination(
                    "CIRSOC SLS1: 1.0D+1.0L",
                    [{"case_number": d_case, "factor": 1.0}, {"case_number": l_case, "factor": 1.0}],
                    "SLS",
                )
            )

        return {"created_count": len(created), "combinations": created}

    def list_load_cases(self) -> dict[str, Any]:
        proj = self._ensure_project()
        col = proj.Structure.Cases.GetAll()
        items = []
        for i in range(1, col.Count + 1):
            c = col.Get(i)
            items.append(
                {
                    "number": int(c.Number),
                    "name": str(c.Name),
                    "nature": int(c.Nature),
                }
            )
        return {"count": len(items), "cases": items}

    # ------------------------------------------------------------------
    # Calculation & Results
    # ------------------------------------------------------------------
    def calculate(self, generate_mesh: bool = True) -> dict[str, Any]:
        proj = self._ensure_project()
        t0 = time.time()
        if generate_mesh and proj.Structure.Objects.GetAll().Count > 0:
            try:
                proj.Structure.Objects.Mesh()
            except Exception as exc:
                logger.warning("Mesh warning: %s", exc)
        ok = bool(proj.CalcEngine.Calculate())
        elapsed = round(time.time() - t0, 2)
        return {"success": ok, "elapsed_seconds": elapsed}

    def get_bar_forces(
        self,
        bars: list[int],
        case_number: int,
        n_points: int = 5,
    ) -> dict[str, Any]:
        """Read internal forces (FX, FY, FZ in kN; MX, MY, MZ in kN·m) along bars."""
        proj = self._ensure_project()
        forces_srv = proj.Structure.Results.Bars.Forces
        n_pts = max(2, int(n_points))
        results: list[dict[str, Any]] = []

        for bnum in bars:
            bnum_i = int(bnum)
            stations = []
            max_my = (0.0, 0.0)
            max_fz = (0.0, 0.0)
            max_fx = (0.0, 0.0)
            for k in range(n_pts):
                pos = k / (n_pts - 1)
                fd = forces_srv.Value(bnum_i, int(case_number), pos)
                fx = round(float(fd.FX) / 1000.0, 3)
                fy = round(float(fd.FY) / 1000.0, 3)
                fz = round(float(fd.FZ) / 1000.0, 3)
                mx = round(float(fd.MX) / 1000.0, 3)
                my = round(float(fd.MY) / 1000.0, 3)
                mz = round(float(fd.MZ) / 1000.0, 3)
                stations.append(
                    {
                        "x_rel": round(pos, 3),
                        "FX_kN": fx,
                        "FY_kN": fy,
                        "FZ_kN": fz,
                        "MX_kNm": mx,
                        "MY_kNm": my,
                        "MZ_kNm": mz,
                    }
                )
                if abs(my) > abs(max_my[0]):
                    max_my = (my, round(pos, 3))
                if abs(fz) > abs(max_fz[0]):
                    max_fz = (fz, round(pos, 3))
                if abs(fx) > abs(max_fx[0]):
                    max_fx = (fx, round(pos, 3))

            results.append(
                {
                    "bar": bnum_i,
                    "max_abs_MY_kNm": {"value": max_my[0], "x_rel": max_my[1]},
                    "max_abs_FZ_kN": {"value": max_fz[0], "x_rel": max_fz[1]},
                    "max_abs_FX_kN": {"value": max_fx[0], "x_rel": max_fx[1]},
                    "stations": stations,
                }
            )
        return {"case_number": case_number, "bars": results}

    def get_bar_deflections(
        self,
        bars: list[int],
        case_number: int,
        n_points: int = 5,
    ) -> dict[str, Any]:
        """Read bar deflections UX, UY, UZ (in mm) along bars."""
        proj = self._ensure_project()
        defl_srv = proj.Structure.Results.Bars.Deflections
        n_pts = max(2, int(n_points))
        results: list[dict[str, Any]] = []

        for bnum in bars:
            bnum_i = int(bnum)
            stations = []
            max_uz = (0.0, 0.0)
            for k in range(n_pts):
                pos = k / (n_pts - 1)
                dd = defl_srv.Value(bnum_i, int(case_number), pos)
                ux = round(float(dd.UX) * 1000.0, 3)
                uy = round(float(dd.UY) * 1000.0, 3)
                uz = round(float(dd.UZ) * 1000.0, 3)
                stations.append({"x_rel": round(pos, 3), "UX_mm": ux, "UY_mm": uy, "UZ_mm": uz})
                if abs(uz) > abs(max_uz[0]):
                    max_uz = (uz, round(pos, 3))
            results.append(
                {
                    "bar": bnum_i,
                    "max_abs_UZ_mm": {"value": max_uz[0], "x_rel": max_uz[1]},
                    "stations": stations,
                }
            )
        return {"case_number": case_number, "bars": results}

    def get_node_displacements(self, nodes: list[int], case_number: int) -> dict[str, Any]:
        """Read nodal displacements (mm) and rotations (mrad)."""
        proj = self._ensure_project()
        disp_srv = proj.Structure.Results.Nodes.Displacements
        results = []
        for nnum in nodes:
            d = disp_srv.Value(int(nnum), int(case_number))
            results.append(
                {
                    "node": int(nnum),
                    "UX_mm": round(float(d.UX) * 1000.0, 3),
                    "UY_mm": round(float(d.UY) * 1000.0, 3),
                    "UZ_mm": round(float(d.UZ) * 1000.0, 3),
                    "RX_mrad": round(float(d.RX) * 1000.0, 4),
                    "RY_mrad": round(float(d.RY) * 1000.0, 4),
                    "RZ_mrad": round(float(d.RZ) * 1000.0, 4),
                }
            )
        return {"case_number": case_number, "nodes": results}

    def get_reactions(self, nodes: list[int] | None, case_number: int) -> dict[str, Any]:
        """Read support reactions (kN, kN·m). If nodes is None, reads all supported nodes."""
        proj = self._ensure_project()
        if not nodes:
            all_nodes = self.list_nodes()["nodes"]
            nodes = [n["number"] for n in all_nodes if n.get("support")]

        react_srv = proj.Structure.Results.Nodes.Reactions
        results = []
        sum_fx = sum_fy = sum_fz = 0.0
        for nnum in nodes:
            r = react_srv.Value(int(nnum), int(case_number))
            fx = round(float(r.FX) / 1000.0, 3)
            fy = round(float(r.FY) / 1000.0, 3)
            fz = round(float(r.FZ) / 1000.0, 3)
            mx = round(float(r.MX) / 1000.0, 3)
            my = round(float(r.MY) / 1000.0, 3)
            mz = round(float(r.MZ) / 1000.0, 3)
            sum_fx += fx
            sum_fy += fy
            sum_fz += fz
            results.append(
                {
                    "node": int(nnum),
                    "FX_kN": fx,
                    "FY_kN": fy,
                    "FZ_kN": fz,
                    "MX_kNm": mx,
                    "MY_kNm": my,
                    "MZ_kNm": mz,
                }
            )
        return {
            "case_number": case_number,
            "reactions": results,
            "sum_check": {
                "sum_FX_kN": round(sum_fx, 3),
                "sum_FY_kN": round(sum_fy, 3),
                "sum_FZ_kN": round(sum_fz, 3),
            },
        }
