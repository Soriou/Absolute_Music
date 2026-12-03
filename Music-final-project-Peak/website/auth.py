# Deprecated compatibility shim - actual auth routes are in `auth_routes.py`.
# This file re-exports the `auth` blueprint to avoid breaking imports that expect
# `website.auth.auth` to exist.
from .auth_routes import auth  # re-export blueprint as `auth` for compatibility

__all__ = ['auth']





