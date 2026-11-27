import logging

from odoo import fields, models, api
import json
import xmlrpc
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)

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


class CRMStatusCateg(models.Model):
    _inherit = "th.status.category"

    th_crm_level_ids = fields.Many2many(comodel_name="crm.stage", string="Mối quan hệ (CRM)")
    th_domain_level = fields.Char(compute="_compute_th_domain_level")

    # @api.onchange('th_crm_level_ids')
    # def onchange_th_crm_level_ids(self):
    #     for rec in self:
    #         if rec.th_crm_level_ids and rec.th_status_detail_ids:
    #             rec.th_status_detail_ids.th_crm_level_ids = rec.th_crm_level_ids
    #         else:
    #             rec.th_status_detail_ids.th_crm_level_ids = False

            # return {'domain': {'th_status_detail_ids.th_crm_level_ids': [('id', 'in', rec.th_status_detail_ids.th_crm_level_ids.ids)]}}
            # rec.th_domain_level = json.dumps[('id', 'in', rec.th_status_detail_ids.th_crm_level_ids.ids)]

    @api.depends('th_crm_level_ids')
    def _compute_th_domain_level(self):
        for rec in self:
            domain = []
            if rec.th_crm_level_ids:
                domain.append(('id', 'in', rec.th_crm_level_ids.ids))
            rec.th_domain_level = json.dumps(domain)

    # @api.model
    # def create(self, values):
    #     res = super(CRMStatusCateg, self).create(values)
    #     if not self._context.get('th_test_import', False):
    #         for rec in res:
    #             rec.th_action_sync_b2b_status(rec)
    #     return res

    # def write(self, values):
    #     res = super(CRMStatusCateg, self).write(values)
    #     if not self._context.get('th_test_import', False):
    #         for rec in self:
    #             rec.th_action_sync_b2b_status(rec)
    #     return res

    # def unlink(self):
    #     for rec in self:
    #         rec.with_context(is_delete=True).th_action_sync_b2b_status(rec)
    #     res = super(CRMStatusCateg, self).unlink()
    #     return res

    # def th_action_sync_b2b_status(self, res):
    #     vals = {}
    #     if not res:
    #         return
    #     try:
    #         server_api, result_apis = _get_server_aff(self)
    #         db = server_api.th_db_api
    #         uid_api = server_api.th_uid_api
    #         password = server_api.th_password
    #         for rec in res:
    #             # vals_detail = [(, 0, 0)] + [(0, 0, {''})for detail in rec.th_status_detail_ids]
    #
    #             vals = {'name': rec.name,
    #                     'sequence': rec.sequence,
    #                     'th_description': rec.th_description,
    #                     'th_type': 'crm',
    #                     'th_crm_level_ids': [(6, 0, rec.th_crm_level_ids.mapped('th_stage_b2b_id'))],
    #                     'th_status_detail_ids': [(6, 0, rec.th_status_detail_ids.mapped('th_s_c_d_b2b_id'))],
    #                     'th_s_c_samp_id': rec.id}
    #             if not rec.th_s_c_b2b_id and not self._context.get('is_delete'):
    #                 status = result_apis.execute_kw(db, uid_api, password, 'th.status.category', 'create', [vals])
    #                 rec.with_context(th_test_import=True).write({'th_s_c_b2b_id': status})
    #             else:
    #                 if not self._context.get('is_delete'):
    #                     status = result_apis.execute_kw(db, uid_api, password, 'th.status.category', 'write',
    #                                                    [[rec.th_s_c_b2b_id], vals])
    #                 else:
    #                     status = result_apis.execute_kw(db, uid_api, password, 'th.status.category', 'unlink',
    #                                                    [[rec.th_s_c_b2b_id]])
    #     except Exception as e:
    #         _logger.exception("%s", e)
    #         self.env['th.log.api'].create({
    #             'state': 'error',
    #             'th_model': str(self._name),
    #             'th_description': str(e),
    #             'th_record_id': str(res.ids),
    #             'th_input_data': str(vals),
    #             'th_function_call': str('th_action_sync_b2b_status'),
    #         })
    #         return
