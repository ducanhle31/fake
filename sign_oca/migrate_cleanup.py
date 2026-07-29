"""Cleanup / reset sign_oca data before re-running migration.

Usage inside Odoo shell:
>>> exec(open('D:/Ee/odoo-16.0+e.20230313/custom-addons/sign_oca/migrate_cleanup.py').read())
>>> env.cr.commit()

Or one-liner:
>>> exec(open('D:/Ee/odoo-16.0+e.20230313/custom-addons/sign_oca/migrate_cleanup.py').read()); env.cr.commit()
"""

import logging

_logger = logging.getLogger(__name__)


def cleanup(env):
    """Delete all sign_oca data in correct order (respect FK)."""
    models = [
        "sign.oca.request.log",
        "sign.oca.request.signer",
        "sign.oca.request",
        "sign.oca.template.item",
        "sign.oca.template",
    ]
    for model in models:
        records = env[model].search([])
        count = len(records)
        records.unlink()
        _logger.info("Deleted %d records from %s", count, model)
        print(f" - {model}: deleted {count}")
    print("Done. Sign_oca data cleared.")


# Auto-run khi exec() trong Odoo shell
def _get_shell_env():
    import inspect

    for frame_info in inspect.stack():
        frame = frame_info.frame
        env_ref = frame.f_locals.get("env")
        if env_ref is not None:
            return env_ref
    return None


def _try_auto_run():
    try:
        env_ref = _get_shell_env()
        if env_ref is not None:
            cleanup(env_ref)
    except Exception as exc:
        print(f"[migrate_cleanup] Error: {exc}")


_try_auto_run()
