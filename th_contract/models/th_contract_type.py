from odoo import models, _
from odoo.exceptions import ValidationError


class HrContractType(models.Model):
    _inherit = 'hr.contract.type'

    def unlink(self):
        
        protected_xmlids = [
            'th_contract.th_contract_type_probation',
            'th_contract.th_contract_type_internship',
            'th_contract.th_contract_type_first',
            'th_contract.th_contract_type_second',
            'th_contract.th_contract_type_third',
            'th_contract.th_contract_type_termination',
            'th_contract.th_contract_type_appointment',
        ]

        # Lấy id các bản ghi không được xóa 
        protected_ids = set()
        for xmlid in protected_xmlids:
            rec = self.env.ref(xmlid, raise_if_not_found=False)
            if rec:
                protected_ids.add(rec.id)   

        # Nếu có bản ghi thuộc danh sách thì không cho xóa
        blocked = self.filtered(lambda r: r.id in protected_ids)
        if blocked:
            names = ", ".join(blocked.mapped('name'))
            raise ValidationError(_("Không được xóa kểu hợp đồng mặc định: %s") % names)

        return super(HrContractType, self).unlink()

    