from . import transit_to_maintenance

# Load Enterprise extension có điều kiện khi helpdesk module đã cài
try:
    from odoo.addons import helpdesk as _helpdesk_check  # noqa: F401
    from . import transit_to_maintenance_enterprise
except ImportError:
    pass