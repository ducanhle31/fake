# -*- coding: utf-8 -*-
from odoo import models
from odoo.tools.safe_eval import safe_eval
from odoo import _


class HrSalaryRule(models.Model):
    _inherit = 'hr.salary.rule'

    def _compute_rule(self, localdict):
        """
        Override để đảm bảo localdict có giá trị mặc định trước khi thực thi code
        """
        self.ensure_one()
        
        if self.amount_select == 'code':
            localdict.setdefault('result', 0.0)
            localdict.setdefault('result_qty', 1.0)
            localdict.setdefault('result_rate', 100.0)
            
            try:
                safe_eval(self.amount_python_compute or '0.0', localdict, mode='exec', nocopy=True)
                result = float(localdict.get('result') or 0.0)
                result_qty = float(localdict.get('result_qty') or 1.0)
                result_rate = float(localdict.get('result_rate') or 100.0)
                return result, result_qty, result_rate
            except Exception as e:
                self._raise_error(localdict, _("Mã python sai:") , e)
        
        return super(HrSalaryRule, self)._compute_rule(localdict)