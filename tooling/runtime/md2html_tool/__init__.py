"""Markdown to styled, offline HTML with Mermaid pre-rendered as inline SVG."""
from .converter import ImageError, MermaidError, convert_file, extract_title, make_html

__version__ = "2.2.0"
__all__ = ["ImageError", "MermaidError", "convert_file", "extract_title", "make_html", "__version__"]
