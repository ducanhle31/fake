import logging

from odoo import fields, models, api
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)
# import xmlrpc
#
# def _get_server_aff(self):
#     server_api = self.env['th.api.server'].search([('state', '=', 'deploy'), ('th_type', '=', 'aff')], limit=1,
#                                                   order='id desc')
#     if not server_api:
#         raise ValidationError('Không tìm thấy server!')
#     try:
#         result_apis = xmlrpc.client.ServerProxy('{}/xmlrpc/2/object'.format(server_api.th_url_api))
#         return server_api, result_apis
#     except Exception as e:
#         _logger.exception("%s", e)
#         return False


class ThStatusDetail(models.Model):
    _inherit = "th.status.detail"

    th_crm_level_ids = fields.Many2many(comodel_name="crm.stage", string="Mối quan hệ (CRM)", domain='th_domain_level')
    th_domain_level = fields.Char(related='th_status_category_id.th_domain_level')
    move_into_warehouse = fields.Boolean(string="Tự động chuyển vào kho")
    th_is_new_stage_lead = fields.Boolean(string="Là trạng thái khi tạo mới từ CSKH", default=False)
    th_can_be_lead = fields.Boolean(string="Là trạng thái đánh dấu cơ hội có nhu cầu", default=False)

    @api.constrains('name')
    def _check_name(self):
        for rec in self:
            exist_crm_detail = self.search([('name', 'in', ['True', rec.name]), ('id', '!=', rec.id), ('th_type', '=', 'crm')])
            if exist_crm_detail:
                raise ValidationError("Tên trạng thái %s đã tồn tại ở nhóm trạng thái %s" % (rec.name,exist_crm_detail.th_status_category_id.name))

    @api.constrains('th_is_new_stage_lead')
    def _check_th_is_new_stage_lead(self):
        for rec in self:
            if rec.th_is_new_stage_lead and self.search([('th_is_new_stage_lead', '=', True), ('id', '!=', rec.id)]):
                raise ValidationError("Trạng thái khi tạo mới CSKH đã được đánh dấu rồi!")
    # @api.model
    # def create(self, values):
    #     res = super(ThStatusDetail, self).create(values)
    #     if not self._context.get('th_test_import', False):
    #         for rec in res:
    #             if rec.th_type in ['crm', 'ccs']:
    #                 rec.th_action_sync_b2b_status_detail(rec)
    #     return res

    # def write(self, values):
    #     res = super(ThStatusDetail, self).write(values)
    #     if not self._context.get('th_test_import', False):
    #         for rec in self:
    #             if rec.th_type in ['crm', 'ccs']:
    #                 rec.th_action_sync_b2b_status_detail(rec)
    #     return res
    #
    # def unlink(self):
    #     for rec in self:
    #         if rec.th_type in ['crm', 'ccs']:
    #             rec.with_context(is_delete=True).th_action_sync_b2b_status_detail(rec)
    #     res = super(ThStatusDetail, self).unlink()
    #     return res

    # def th_action_sync_b2b_status_detail(self, res):
    #     vals = {}
    #     if not res:
    #         return
    #     try:
    #         server_api, result_apis = _get_server_aff(self)
    #         db = server_api.th_db_api
    #         uid_api = server_api.th_uid_api
    #         password = server_api.th_password
    #         for rec in res:
    #             vals = {'name': rec.name,
    #                     'sequence': rec.sequence,
    #                     'th_description': rec.th_description,
    #                     'th_type': 'crm',
    #                     'th_crm_level_ids': [(6, 0, rec.th_crm_level_ids.mapped('th_stage_b2b_id'))],
    #                     'th_s_c_d_samp_id': rec.id}
    #             if not rec.th_s_c_d_b2b_id and not self._context.get('is_delete'):
    #                 status_detail = result_apis.execute_kw(db, uid_api, password, 'th.status.detail', 'create', [vals])
    #                 rec.with_context(th_test_import=True).write({'th_s_c_d_b2b_id': status_detail})
    #             else:
    #                 if not self._context.get('is_delete'):
    #                     status_detail = result_apis.execute_kw(db, uid_api, password, 'th.status.detail', 'write',
    #                                                     [[rec.th_s_c_d_b2b_id], vals])
    #                 else:
    #                     status_detail = result_apis.execute_kw(db, uid_api, password, 'th.status.detail', 'unlink',
    #                                                     [[rec.th_s_c_d_b2b_id]])
    #     except Exception as e:
    #         _logger.exception("%s", e)
    #         self.env['th.log.api'].create({
    #             'state': 'error',
    #             'th_model': str(self._name),
    #             'th_description': str(e),
    #             'th_record_id': str(res.ids),
    #             'th_input_data': str(vals),
    #             'th_function_call': str('th_action_sync_b2b_status_detail'),
    #         })
    #         return
