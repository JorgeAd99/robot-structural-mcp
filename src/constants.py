"""Verified RobotOM COM enum constants extracted from Robot 2027 robotom.tlb
and Argentine CIRSOC 201-2005 material / load combination presets.
"""

# IRobotProjectType
PROJECT_TYPES = {
    "frame_2d": 1,     # I_PT_FRAME_2D
    "truss_2d": 2,     # I_PT_TRUSS_2D
    "frame_3d": 4,     # I_PT_FRAME_3D
    "truss_3d": 5,     # I_PT_TRUSS_3D
    "plate": 6,        # I_PT_PLATE
    "shell": 7,        # I_PT_SHELL
    "building": 19,    # I_PT_BUILDING
}

# IRobotLabelType
I_LT_SUPPORT = 0
I_LT_BAR_SECTION = 3
I_LT_BAR_RELEASE = 4
I_LT_MATERIAL = 8
I_LT_PANEL_THICKNESS = 11

# IRobotObjectType
I_OT_NODE = 0
I_OT_BAR = 1
I_OT_CASE = 2
I_OT_PANEL = 4

# IRobotMaterialType
MATERIAL_TYPES = {
    "steel": 1,        # I_MT_STEEL
    "acero": 1,
    "concrete": 2,     # I_MT_CONCRETE
    "hormigon": 2,
    "timber": 4,       # I_MT_TIMBER
    "madera": 4,
}

# IRobotBarSectionType
I_BST_STANDARD = 0
I_BST_NS_RECT = 5
I_BST_NS_TUBE = 4
I_BST_NS_I = 2

# IRobotBarSectionShapeType
I_BSST_USER_RECT = 92
I_BSST_USER_CIRC_FILLED = 101
I_BSST_CONCR_BEAM_RECT = -3
I_BSST_CONCR_COL_R = -108

# IRobotBarSectionDataValue
I_BSDV_D = 12   # Height (h) or Diameter (d)
I_BSDV_BF = 13  # Width (b)

# IRobotThicknessType / IRobotThicknessHomoType
I_TT_HOMOGENEOUS = 0
I_THT_CONSTANT = 0

# IRobotComponentType
I_CT_GEO_POINT_3D = 6
I_CT_GEO_SEGMENT_LINE = 9
I_CT_GEO_CONTOUR = 13
I_CT_POINTS_ARRAY = 41

# IRobotCaseNature
CASE_NATURES = {
    "permanent": 0,     # I_CN_PERMANENT (D - Carga Muerta)
    "dead": 0,
    "muerta": 0,
    "d": 0,
    "live": 1,          # I_CN_EXPLOATATION (L - Sobrecarga de Uso)
    "exploitation": 1,
    "viva": 1,
    "l": 1,
    "wind": 2,          # I_CN_WIND (W - Viento)
    "viento": 2,
    "w": 2,
    "snow": 3,          # I_CN_SNOW (S - Nieve)
    "nieve": 3,
    "s": 3,
    "temperature": 4,   # I_CN_TEMPERATURE (T)
    "temperatura": 4,
    "accidental": 5,    # I_CN_ACCIDENTAL
    "seismic": 6,       # I_CN_SEISMIC (E - Sismo)
    "sismo": 6,
    "e": 6,
}

# IRobotCaseAnalizeType
I_CAT_STATIC_LINEAR = 1

# IRobotCombinationType
COMBINATION_TYPES = {
    "uls": 0,   # I_CBT_ULS (Estado Límite Último)
    "elu": 0,
    "sls": 1,   # I_CBT_SLS (Estado Límite de Servicio)
    "els": 1,
    "als": 2,   # I_CBT_ALS (Accidental)
}

# IRobotLoadRecordType
I_LRT_NODE_FORCE = 0
I_LRT_BAR_FORCE_CONCENTRATED = 3
I_LRT_BAR_UNIFORM = 5
I_LRT_DEAD = 7
I_LRT_UNIFORM = 26  # Uniform surface load on panel/slab

# IRobotNodeForceRecordValues
I_NFRV_FX = 0
I_NFRV_FY = 1
I_NFRV_FZ = 2
I_NFRV_CX = 3
I_NFRV_CY = 4
I_NFRV_CZ = 5

# IRobotBarUniformRecordValues
I_BURV_PX = 0
I_BURV_PY = 1
I_BURV_PZ = 2
I_BURV_LOCAL = 11

# IRobotBarForceConcentratedRecordValues
I_BFCRV_FX = 0
I_BFCRV_FY = 1
I_BFCRV_FZ = 2
I_BFCRV_CX = 3
I_BFCRV_CY = 4
I_BFCRV_CZ = 5
I_BFCRV_X = 6
I_BFCRV_RELATIVE = 13

# IRobotDeadRecordValues
I_DRV_X = 0
I_DRV_Y = 1
I_DRV_Z = 2
I_DRV_COEFF = 3
I_DRV_ENTIRE_STRUCTURE = 15

# IRobotUniformRecordValues (surface load on panels)
I_URV_PX = 0
I_URV_PY = 1
I_URV_PZ = 2
I_URV_LOCAL_SYSTEM = 11

# CIRSOC 201-2005 Material Presets (SI units: Pa, N/m3)
# E_c = 4700 * sqrt(f'c [MPa]) [MPa]
CIRSOC_MATERIALS = {
    "H-20": {
        "type": "concrete",
        "E": 21.019e9,
        "nu": 0.2,
        "gamma": 24000.0,
        "fck": 20.0e6,
        "description": "Hormigón H-20 (CIRSOC 201, f'c=20 MPa)",
    },
    "H-25": {
        "type": "concrete",
        "E": 23.500e9,
        "nu": 0.2,
        "gamma": 24000.0,
        "fck": 25.0e6,
        "description": "Hormigón H-25 (CIRSOC 201, f'c=25 MPa)",
    },
    "H-30": {
        "type": "concrete",
        "E": 25.743e9,
        "nu": 0.2,
        "gamma": 24000.0,
        "fck": 30.0e6,
        "description": "Hormigón H-30 (CIRSOC 201, f'c=30 MPa)",
    },
    "H-35": {
        "type": "concrete",
        "E": 27.806e9,
        "nu": 0.2,
        "gamma": 24000.0,
        "fck": 35.0e6,
        "description": "Hormigón H-35 (CIRSOC 201, f'c=35 MPa)",
    },
    "F-24": {
        "type": "steel",
        "E": 200.0e9,
        "nu": 0.3,
        "gamma": 78500.0,
        "fy": 235.0e6,
        "description": "Acero estructural F-24 (CIRSOC 301, Fy=235 MPa)",
    },
    "F-36": {
        "type": "steel",
        "E": 200.0e9,
        "nu": 0.3,
        "gamma": 78500.0,
        "fy": 355.0e6,
        "description": "Acero estructural F-36 (CIRSOC 301, Fy=355 MPa)",
    },
}

# Support Presets
SUPPORT_PRESETS = {
    "fixed": {"ux": True, "uy": True, "uz": True, "rx": True, "ry": True, "rz": True},
    "empotrado": {"ux": True, "uy": True, "uz": True, "rx": True, "ry": True, "rz": True},
    "pinned": {"ux": True, "uy": True, "uz": True, "rx": False, "ry": False, "rz": False},
    "articulado": {"ux": True, "uy": True, "uz": True, "rx": False, "ry": False, "rz": False},
    "roller_z": {"ux": False, "uy": False, "uz": True, "rx": False, "ry": False, "rz": False},
    "movil_z": {"ux": False, "uy": False, "uz": True, "rx": False, "ry": False, "rz": False},
}
