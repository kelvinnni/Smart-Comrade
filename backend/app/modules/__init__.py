"""Module coordination facades.

Canonical implementations live in app.models, app.schemas and app.services.
Each facade re-exports the layers that belong to one platform module so module
code can depend on a single, stable import surface.
"""
