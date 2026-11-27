from odoo import fields, models, exceptions


class ProfileBatches(models.Model):
    _name = "th.profile.batches"
    _description = "Lô hồ sơ"

    # def _th_module_crm(self):
    #     crm_origin_ids = self.env.ref('th_setup_parameters.th_crm_module')
    #     return [('th_module_ids', 'in', crm_origin_ids.ids)]

    name = fields.Char(string="Đợt bàn giao", required=True)
    th_origin_id = fields.Many2one(comodel_name="th.origin", string="Trường")

    def th_action_batch(self):
        if self.env['th.student.profile'].browse(self._context.get('active_ids')).filtered(lambda d: d.th_profile_status != 'full' or d.th_profile_status != 'minimum'):
            raise exceptions.ValidationError('Tồn tại hồ sơ thiếu. \n Vui lòng kiểm tra lại!')
        self.env['th.student.profile'].browse(self._context.get('active_ids')).write({'th_date_of_delivery': fields.Date.today(), 'th_handover_status': 'handed_over', 'th_profile_batches_id': self.id})