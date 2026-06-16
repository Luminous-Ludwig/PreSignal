"""Utilidades compartidas: configuracion, logging y manejo de rutas.

Todas las rutas del proyecto se resuelven de forma ROBUSTA respecto al directorio
de trabajo: se anclan a la raiz del paquete PreSignal (la carpeta que contiene
`src/`), de modo que el pipeline funciona tanto si se ejecuta con
`python main.py` desde dentro de PreSignal como con `python PreSignal/main.py`
desde la raiz del repositorio.
"""

import logging
from pathlib import Path

import yaml

_LOGGER_NAME = "presignal"

# Raiz del proyecto = carpeta PreSignal/ (padre de src/).
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def load_config(path: str | None = None) -> dict:
    """Carga el archivo de configuracion YAML (por defecto PreSignal/config.yaml)."""
    cfg_path = Path(path) if path else PROJECT_ROOT / "config.yaml"
    with open(cfg_path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def get_logger(name: str = _LOGGER_NAME) -> logging.Logger:
    """Devuelve un logger configurado (idempotente)."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s",
                                datefmt="%H:%M:%S")
        handler.setFormatter(fmt)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


def _anchor(rel: str) -> Path:
    """Ancla una ruta relativa de config a la raiz del proyecto."""
    p = Path(rel)
    return p if p.is_absolute() else PROJECT_ROOT / p


def ensure_dirs(config: dict) -> None:
    """Crea los directorios de salida si no existen."""
    for key in ("processed_dir", "outputs_dir", "figures_dir", "tables_dir"):
        _anchor(config["paths"][key]).mkdir(parents=True, exist_ok=True)


def raw_path(config: dict, *parts: str) -> Path:
    """Construye una ruta dentro del directorio de datos crudos."""
    return _anchor(config["paths"]["raw_dir"]).joinpath(*parts)


def processed_path(config: dict, *parts: str) -> Path:
    return _anchor(config["paths"]["processed_dir"]).joinpath(*parts)


def output_path(config: dict, *parts: str) -> Path:
    return _anchor(config["paths"]["outputs_dir"]).joinpath(*parts)
