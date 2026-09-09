import sys
import os

# Prevent namespace collision when Odoo addon folder 'fastapi' shadows pip package 'fastapi'
if __name__ == "fastapi":
    current_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(current_dir)
    orig_path = sys.path[:]
    sys.path = [p for p in sys.path if os.path.abspath(p or ".") != parent_dir]
    try:
        import importlib
        real_fastapi = importlib.import_module("fastapi")
        sys.modules["fastapi"] = real_fastapi
        globals().update(real_fastapi.__dict__)
    finally:
        sys.path = orig_path
else:
    from . import models
    from . import fastapi_dispatcher
    from . import error_handlers

