from . import models
from . import wizard


def post_init_hook(cr, registry):
    """Load action Enterprise nếu module helpdesk (Enterprise) đã được cài."""
    from odoo import api, SUPERUSER_ID
    env = api.Environment(cr, SUPERUSER_ID, {})
    # Kiểm tra model helpdesk.ticket có tồn tại không
    if 'helpdesk.ticket' in env:
        env['ir.ui.menu']  # trigger model loading
        try:
            env['base.automation']  # no-op, just testing env
        except Exception:
            pass
        # Load file XML Enterprise
        import os
        xml_file = os.path.join(
            os.path.dirname(__file__),
            'wizard', 'transit_to_maintenance_wizard_enterprise.xml'
        )
        if os.path.exists(xml_file):
            import logging
            _logger = logging.getLogger(__name__)
            try:
                from odoo.tools import convert_file
                convert_file(
                    env,
                    'th_helpdesk_maintenance',
                    'wizard/transit_to_maintenance_wizard_enterprise.xml',
                    None,
                    mode='init',
                    noupdate=False,
                    kind='data',
                )
                _logger.info('th_helpdesk_maintenance: Đã load action Enterprise cho helpdesk.ticket')
            except Exception as e:
                _logger.warning('th_helpdesk_maintenance: Không thể load action Enterprise: %s', e)