"""Sphinx configuration of the jQMC validation and benchmark site."""

import pathlib
import sys
from datetime import datetime

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
from make_docs import write_pages  # noqa: E402

# The result pages are rendered from results/ at every build (not tracked).
write_pages(str(HERE))

extensions = ["myst_parser"]
myst_enable_extensions = ["linkify", "colon_fence", "attrs_inline"]
myst_heading_anchors = 4

master_doc = "index"
exclude_patterns = ["_build"]

project = "jQMC validation and benchmark"
author = "Kosuke Nakano"
copyright = f"{datetime.now().year}, {author}"

html_theme = "sphinx_book_theme"
html_theme_options = {
    "icon_links": [
        {"name": "GitHub", "url": "https://github.com/jqmc-project/jQMC-benchmark", "icon": "fa-brands fa-github"},
    ],
}
html_title = "jQMC validation and benchmark"
