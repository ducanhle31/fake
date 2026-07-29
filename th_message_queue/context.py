from odoo.modules.registry import Registry
import odoo

def get_env(user_id=False):
    dbname = odoo.tools.config['dbfilter']
    registry = Registry(dbname)
    cr = registry.cursor()
    if not user_id:
        env = odoo.api.Environment(cr, odoo.SUPERUSER_ID, {})
        return env, cr
    else:
        env = odoo.api.Environment(cr, user_id, {})
        return env, cr

def close_cr(cr):
    cr.close()
