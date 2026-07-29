from odoo import api, models

class HrPayrollStructure(models.Model):
    _inherit = 'hr.payroll.structure'

    @api.model
    def _get_default_rule_ids(self):
        defaults = super(HrPayrollStructure, self)._get_default_rule_ids()
        # Đặt active=False cho tất cả các rule được tạo mặc định
        for command in defaults:
            if isinstance(command, (list, tuple)) and len(command) == 3 and isinstance(command[2], dict):
                command[2]['active'] = False  
        return defaults