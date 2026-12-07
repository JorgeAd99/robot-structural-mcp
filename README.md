# robot-structural-mcp

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Platform: Windows](https://img.shields.io/badge/platform-Windows-lightgrey.svg)](https://www.microsoft.com/windows)
[![MCP](https://img.shields.io/badge/MCP-FastMCP-green.svg)](https://modelcontextprotocol.io/)

A **Model Context Protocol (MCP)** server for controlling **Autodesk Robot Structural Analysis Professional** using natural language from AI assistants (Google Antigravity, Claude Desktop, Cursor, VS Code, etc.) via the official Windows COM API (`RobotOM`).

---

## Features

- **Full structural geometry:** create, list, and delete **nodes**, **bars**, and **slabs/panels** (3D contours).
- **Properties & materials:**
  - Built-in **CIRSOC 201 / 301** presets (`H-20`, `H-25`, `H-30`, `H-35`, `F-24`, `F-36`) plus custom materials.
  - Rectangular sections (beams and columns), circular sections, and standard catalog steel profiles (e.g., `IPE 200`, `HEB 200`, `UPN 160`).
  - Homogeneous constant thicknesses for slabs and walls.
- **Supports:** quick presets (`fixed`, `pinned`, `roller_z`) as well as custom degrees of freedom and elastic springs (`kx`, `ky`, `kz`).
- **Loads & combinations:**
  - Self-weight, nodal forces/moments, uniform and point bar loads, and uniform surface loads on panels/slabs.
  - Manual load combinations plus a one-call **CIRSOC 201 ULS & SLS combination generator**.
- **Analysis & results:**
  - Automatic panel meshing and finite-element calculation.
  - Read bar internal forces (`FX` axial, `FY`/`FZ` shear, `MX` torsion, `MY`/`MZ` bending moments + max envelope), bar deflections (`mm`), nodal displacements (`mm`/`mrad`), and support reactions (`kN`/`kN·m` + equilibrium sum check `ΣF`).
- **Automatic unit conversion:** Robot's internal COM API uses SI base units (`N`, `m`, `Pa`), while this MCP server accepts and returns standard engineering units (`m`, `kN`, `kN·m`, `kN/m`, `kN/m²`, `MPa`, `mm`, `mrad`).

---

## System Requirements

- **Windows OS** (required for Windows COM / `pywin32`).
- **Python 3.10 or higher**.
- **Autodesk Robot Structural Analysis Professional** installed and licensed (tested with Robot 2027).

---

## Installation

```powershell
# 1. Clone the repository
git clone https://github.com/JorgeAd99/robot-structural-mc.git
cd robot-structural-mc

# 2. Create a virtual environment
python -m venv .venv

# 3. Install dependencies
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install "mcp==1.26.0" "fastmcp==3.1.0" "pywin32>=310" "pydantic>=2.0.0"
```

---

## MCP Client Configuration

Add the `robotStructural` entry to your MCP client configuration file (replace `C:\\path\\to\\robot-structural-mc` with your actual clone path):

- **Google Antigravity:** `~/.gemini/config/mcp_config.json`
- **Claude Desktop:** `%APPDATA%\Claude\claude_desktop_config.json`
- **Cursor:** `.cursor/mcp.json`

```json
{
  "mcpServers": {
    "robotStructural": {
      "command": "C:\\path\\to\\robot-structural-mc\\.venv\\Scripts\\python.exe",
      "args": [
        "C:\\path\\to\\robot-structural-mc\\src\\server.py"
      ]
    }
  }
}
```

> **Important:** Use the absolute path to `python.exe` inside your `.venv` so the client loads `pywin32` and the pinned `mcp`/`fastmcp` versions.

---

## Available MCP Tools (7)

| Tool | Description |
| :--- | :--- |
| `manage_session` | Connect to or launch Robot, create a project (`frame_3d`, `frame_2d`, `shell`, `plate`, `building`, `truss_3d`), open/save `.rtd` files, refresh the view, and check status. |
| `manage_geometry` | Create, list, and delete nodes, bars, and 3D contour panels/slabs. |
| `manage_properties` | Create and assign materials (including CIRSOC presets), bar sections (rectangular, circular, standard catalog profiles), and panel thicknesses. |
| `manage_supports` | Create and assign nodal supports (fixed, pinned, roller, custom DOFs, or elastic springs). |
| `manage_loads` | Create load cases, self-weight, nodal/bar/surface loads, manual combinations, and automatic **CIRSOC 201** combinations. |
| `run_analysis` | Automatically mesh panels/slabs and run the structural analysis. |
| `get_results` | Extract bar internal forces (`kN`, `kN·m`), bar deflections (`mm`), nodal displacements (`mm`, `mrad`), and support reactions (`kN`, `kN·m` + `ΣF` equilibrium check). |

---

## Example Prompt

Once configured in your AI assistant:

> *"Connect to Robot, create a new 3D frame project, define H-25 concrete, a 20×45 cm beam section, and 25×25 cm column sections. Model a 5 m span, 3 m tall portal frame with fixed bases, apply self-weight + 12 kN/m dead load + 8 kN/m live load on the beam, generate CIRSOC 201 load combinations, run the calculation, and return the maximum bending moment, maximum shear, service deflection, and support reactions."*

---

## Project Structure

```text
robot-structural-mc/
├── src/
│   ├── __init__.py
│   ├── constants.py      # RobotOM COM constants and CIRSOC 201/301 presets
│   ├── robot_adapter.py  # Windows COM adapter (Robot.Application) & unit conversions
│   └── server.py         # FastMCP server (stdio transport)
├── pyproject.toml
├── LICENSE
├── .gitignore
└── README.md
```

---

## Disclaimer

This is an independent open-source project and is **not affiliated with, sponsored by, or endorsed by Autodesk, Inc.** *Autodesk* and *Robot Structural Analysis* are registered trademarks of Autodesk, Inc. A valid, licensed installation of Autodesk Robot Structural Analysis on Windows is required.

## License

Distributed under the **MIT License**. See [LICENSE](LICENSE) for details.
