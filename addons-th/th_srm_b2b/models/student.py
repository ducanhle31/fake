from odoo import api, fields, models


class StudentCare(models.Model):
    _inherit = "th.student"

    def action_view_sale_order_b2b(self):
        action = self.env["ir.actions.actions"]._for_xml_id("th_srm_b2b.th_srm_b2b_sale_orders_action")
        context = {
            'create': 0,
            'edit': 0,
            'delete': 0,
            'sale_order_srm': True,
            'refund_order_srm': True,
            'th_is_srm_b2b': True,
        }
        domain = [('partner_id', '=', self.th_partner_id.id), ('th_sale_order', '=', 'srm')]
        action['context'] = context
        action['domain'] = domain
        return action
        # return {
        #     'name': 'Đơn hàng',
        #     'view_mode': 'tree,form',
        #     'res_model': 'sale.order',
        #     'type': 'ir.actions.act_window',
        #     'target': 'current',
        #     'context': {'create':0, 'edit':0,'sale_order_srm': True,'refund_order_srm': True, 'th_is_srm_b2b': True},
        #     'domain': [('partner_id', '=', self.th_partner_id.id), ('th_sale_order', '=', 'srm')],
        # }

    def action_view_student_profile_b2b(self):
        self.ensure_one()
        return {
            'name': 'Hồ sơ',
            'view_mode': 'form',
            'res_model': 'th.student.profile',
            'type': 'ir.actions.act_window',
            'target': 'new',
            'context': {'default_th_student_id': self.id, 'from_srm_b2b': True},
            'res_id': self.th_student_profile_id.id,
            'domain': [('id', '=', self.th_student_profile_id.id)],
        }

    def write(self, values):
        if self.env.user.id in self.th_owner_id.th_user_partner_srm_b2b_ids.ids:
            values.pop('th_last_check', None)
        result = super(StudentCare, self).write(values)
        return result
