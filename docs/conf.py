"""Sphinx configuration for the FoilGeom documentation.

The user guide is written in MyST Markdown and rendered with ``myst-parser``;
the API reference is generated from docstrings with ``autodoc``.
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

# Make the package importable for autodoc without requiring an install.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

project = "FoilGeom"
author = "Su Tian"
copyright = f"{datetime.now(tz=timezone.utc):%Y}, {author}"

try:
    release = metadata.version("foilgeom")
except metadata.PackageNotFoundError:
    release = "0.1.0"
version = release

extensions = [
    "myst_parser",
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.intersphinx",
    "sphinx.ext.viewcode",
]

source_suffix = {
    ".md": "markdown",
    ".rst": "restructuredtext",
}

myst_enable_extensions = [
    "colon_fence",
    "deflist",
]
myst_heading_anchors = 3

autodoc_typehints = "description"
autodoc_member_order = "bysource"
autodoc_default_options = {
    "members": True,
    "undoc-members": False,
    "show-inheritance": True,
}
# Matplotlib is an optional dependency; do not require it to build the API docs.
autodoc_mock_imports = ["matplotlib"]

intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
    "numpy": ("https://numpy.org/doc/stable/", None),
    "scipy": ("https://docs.scipy.org/doc/scipy/", None),
}

templates_path = ["_templates"]
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]

html_theme = "furo"
html_title = f"FoilGeom {release}"
