"""Versioned API package.

Import ``build_module_router`` to mount the full modular surface under a prefix.
"""
from app.api.v1.modules import MODULES, build_module_router

__all__ = ["MODULES", "build_module_router"]
