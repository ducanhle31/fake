from odoo.modules.registry import Registry
import odoo

registry = odoo.registry(odoo.tools.config['dbfilter']) if odoo.registry(
    odoo.tools.config['dbfilter']) else odoo.registry(odoo.tools.config['db_name'])
def get_env(user_id=False):
    dbname = odoo.tools.config['dbfilter'] if odoo.tools.config['dbfilter'] else odoo.tools.config['db_name']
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
