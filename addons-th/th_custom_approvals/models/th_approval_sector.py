from odoo import api, fields, models

class ThApprovalSector(models.Model):
    _name = 'th.approval.sector.ce'
    _description = 'Lĩnh vực phê duyệt'
    _order = 'sequence, id'

    name = fields.Char(string='Tên', required=True)
    th_description = fields.Text(string="Mô tả", required=True)
    sequence = fields.Integer(string="Sequence")

    def th_action_view_category_ce_to_request(self):
        # Đổi XML ID sang th_custom_approvals
        action = self.env["ir.actions.actions"]._for_xml_id("th_custom_approvals.th_custom_approval_category_of_section_action_new_request")
        context = {
            'default_th_sector_id': self.id,
        }
        action['context'] = context
        return action
