"""factdiff: compare two versions of a text and list only the facts that changed."""
from .core import Change, Report, diff

__all__ = ["Change", "Report", "diff"]
__version__ = "0.1.0"
