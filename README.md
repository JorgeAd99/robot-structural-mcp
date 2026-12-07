# robot-structural-mcp

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Platform: Windows](https://img.shields.io/badge/platform-Windows-lightgrey.svg)](https://www.microsoft.com/windows)
[![MCP](https://img.shields.io/badge/MCP-FastMCP-green.svg)](https://modelcontextprotocol.io/)

Servidor **MCP (Model Context Protocol)** para controlar **Autodesk Robot Structural Analysis Professional** mediante lenguaje natural desde asistentes de IA (Antigravity, Claude Desktop, Cursor, VS Code, etc.) usando la API COM oficial de Windows (`RobotOM`).

---

## Características principales

- **Geometría completa:** creación, listado y borrado de **nodos**, **barras** y **losas/paneles** (contornos 3D).
- **Propiedades y materiales:**
  - Presets integrados **CIRSOC 201 / 301** (`H-20`, `H-25`, `H-30`, `H-35`, `F-24`, `F-36`) y materiales personalizados.
  - Secciones rectangulares (vigas y columnas), circulares y perfiles metálicos de catálogo (ej. `IPE 200`, `HEB 200`, `UPN 160`).
  - Espesores homogéneos para losas y muros.
- **Apoyos:** presets rápidos (`empotrado`/`fixed`, `articulado`/`pinned`, `movil_z`/`roller_z`) y apoyos elásticos (`kx`, `ky`, `kz`).
- **Cargas y combinaciones:**
  - Peso propio, fuerzas nodales, cargas uniformes y puntuales en barras, cargas superficiales en losas.
  - Combinaciones manuales y **generador automático de combinaciones CIRSOC 201** (ELU y ELS).
- **Cálculo y resultados:**
  - Mallado automático de paneles y ejecución del cálculo estructural.
  - Lectura de esfuerzos en barras (`FX` axial, `FY`/`FZ` cortantes, `MX` torsor, `MY`/`MZ` momentos flectores + envolvente máxima), flechas en barras (`mm`), desplazamientos nodales (`mm`/`mrad`) y reacciones en apoyos (`kN`/`kN·m` + verificación de equilibrio `ΣF`).
- **Conversión automática de unidades:** la API interna de Robot trabaja en unidades SI (`N`, `m`, `Pa`), pero el servidor MCP acepta y devuelve unidades de ingeniería (`m`, `kN`, `kN·m`, `kN/m`, `kN/m²`, `MPa`, `mm`, `mrad`).

---

## Requisitos del sistema

- **Windows** (requerido por la interfaz Windows COM / `pywin32`).
- **Python 3.10 o superior**.
- **Autodesk Robot Structural Analysis Professional** instalado y activado (probado en Robot 2027).

---

## Instalación

```powershell
# 1. Clonar el repositorio
git clone https://github.com/JorgeAd99/robot-structural-mc.git
cd robot-structural-mc

# 2. Crear y activar entorno virtual
python -m venv .venv

# 3. Instalar dependencias
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install "mcp==1.26.0" "fastmcp==3.1.0" "pywin32>=310" "pydantic>=2.0.0"
```

---

## Configuración en tu cliente MCP

Agregá el bloque `robotStructural` a tu archivo de configuración MCP (reemplazando `C:\\ruta\\a\\robot-structural-mc` por la ruta real donde clonaste el repositorio):

- **Google Antigravity:** `~/.gemini/config/mcp_config.json`
- **Claude Desktop:** `%APPDATA%\Claude\claude_desktop_config.json`
- **Cursor:** `.cursor/mcp.json`

```json
{
  "mcpServers": {
    "robotStructural": {
      "command": "C:\\ruta\\a\\robot-structural-mc\\.venv\\Scripts\\python.exe",
      "args": [
        "C:\\ruta\\a\\robot-structural-mc\\src\\server.py"
      ]
    }
  }
}
```

> **Importante:** Usá la ruta absoluta al `python.exe` dentro del `.venv` para asegurarte de que se carguen `pywin32` y las versiones exactas de `mcp`/`fastmcp`.

---

## Herramientas MCP disponibles (7)

| Herramienta | Descripción |
| :--- | :--- |
| `manage_session` | Conectar/abrir Robot, crear proyecto (`frame_3d`, `frame_2d`, `shell`, `plate`, `building`, `truss_3d`), abrir/guardar `.rtd`, refrescar vista y consultar estado. |
| `manage_geometry` | Crear, listar y eliminar nodos, barras y losas/paneles 3D. |
| `manage_properties` | Crear y asignar materiales (con presets CIRSOC), secciones (rectangulares, circulares, perfiles de catálogo) y espesores de losas. |
| `manage_supports` | Crear y asignar apoyos nodales (fijos, articulados, móviles o elásticos). |
| `manage_loads` | Crear estados de carga, peso propio, cargas nodales/lineales/superficiales, combinaciones manuales y generador automático **CIRSOC 201**. |
| `run_analysis` | Mallado automático de paneles/losas y ejecución del cálculo estructural. |
| `get_results` | Extraer esfuerzos en barras (`kN`, `kN·m`), flechas (`mm`), desplazamientos nodales (`mm`, `mrad`) y reacciones en apoyos (`kN`, `kN·m` + chequeo `ΣF`). |

---

## Ejemplo de uso en lenguaje natural

Una vez configurado en tu asistente de IA:

> *"Conectate a Robot, creá un pórtico 3D nuevo, definí hormigón H-25, sección de viga 20×45 cm y columnas 25×25 cm. Modelá un pórtico simple de 5 m de luz y 3 m de altura con bases empotradas, cargá peso propio + 12 kN/m de carga muerta + 8 kN/m de sobrecarga en la viga, generá las combinaciones CIRSOC 201, corré el cálculo y devolveme el momento flector máximo, cortante máximo, flecha en servicio y reacciones."*

---

## Estructura del proyecto

```text
robot-structural-mc/
├── src/
│   ├── __init__.py
│   ├── constants.py      # Constantes COM de RobotOM y presets CIRSOC 201/301
│   ├── robot_adapter.py  # Adaptador COM (Robot.Application) y conversión de unidades
│   └── server.py         # Servidor FastMCP (transporte stdio)
├── pyproject.toml
├── LICENSE
├── .gitignore
└── README.md
```

---

## Aviso legal

Este es un proyecto independiente de código abierto y **no está afiliado, patrocinado ni respaldado por Autodesk, Inc.** *Autodesk* y *Robot Structural Analysis* son marcas registradas de Autodesk, Inc. El uso de este servidor requiere una instalación válida y licenciada de Autodesk Robot Structural Analysis en Windows.

## Licencia

Distribuido bajo licencia **MIT**. Consultá el archivo [LICENSE](LICENSE) para más detalles.
