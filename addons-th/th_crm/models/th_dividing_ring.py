from uuid import uuid4

from odoo import api, fields, models
import xmlrpc.client
import json

from odoo.exceptions import ValidationError


class ThDividingRing(models.Model):
    _name = 'th.dividing.ring'
    _description = 'Vòng chia'

    name = fields.Char(string="Vòng chia", required=True)
    th_user_ids = fields.Many2many(comodel_name="res.users", string="Thành viên")
    th_flag = fields.Char("Cờ")
    th_is_partner_dividing = fields.Boolean(string="Là vòng chia của đối tác")
    th_is_css_dividing = fields.Boolean(string="Là vòng chia của CSKH")
    th_is_crm_lead_dividing = fields.Boolean(string="Là vòng chia của cơ hội")
    th_origin_id = fields.Many2one(comodel_name='th.origin', string="Trường", domain=[('th_module_ids.name', '=', 'CRM')])
    th_dividing_ring_b2b_id = fields.Integer(string="Id vòng chia B2B")
    th_uuid = fields.Char(string="UUID")

    @api.constrains('name')
    def _constraint_name(self):
        if any(self.search([('id', '!=', rec.id), ('name', '=', rec.name)]) for rec in self):
            raise ValidationError("Tên vòng chia không được trùng, kiểm tra lại!")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # Sinh UUID cho bản ghi mới nếu chưa có
            if not vals.get('th_uuid'):
                vals['th_uuid'] = str(uuid4())
        res = super().create(vals_list)
        flag = 0
        for rec in res:
            # if not self._context.get('th_test_import', False):
            #     rec.th_sync_b2b_dividing(rec)
            rec.th_flag = json.dumps([flag, False])
        return res

    def write(self, vals):
        res = super().write(vals)
        FIELDS_SYNC = ['th_is_partner_dividing', 'th_origin_id']
        # for rec in self:
        #     if not self._context.get('th_test_import', False) and list(filter(lambda x: x in FIELDS_SYNC, list(vals.keys()))):
        #         rec.th_sync_b2b_dividing(rec)
        if vals.get('th_user_ids'):
            members_ids = self.th_user_ids.ids
            members_ids.sort()
            th_flag_dict = json.loads(self.th_flag) if self.th_flag else [0, False]
            member_id = th_flag_dict[1] if th_flag_dict else False
            if not member_id:
                return res
            if member_id in members_ids:
                self.th_flag = json.dumps([members_ids.index(member_id), member_id])
                return res
            if len(members_ids) == 0 or max(members_ids) < member_id:
                flag = 0
                self.th_flag = json.dumps([flag, False])
                return res
            for index, member in enumerate(members_ids):
                if member > member_id:
                    self.th_flag = json.dumps([index, member])
                    return res
            return res

    def action_assign_leads_dividing_ring(self):
        member_ids = self.th_user_ids.ids
        if not member_ids:
            return
        member_ids.sort()
        flag = 0
        th_flag = json.loads(self.th_flag) if self.th_flag else [0, False]
        flag = th_flag[0]
        result = member_ids[flag]
        flag = (flag + 1) % len(member_ids)
        self.th_flag = json.dumps([flag, member_ids[flag]])
        return result

    # def unlink(self):
    #     for rec in self:
    #         rec.with_context(is_delete=True).th_sync_b2b_dividing(rec)
    #     res = super().unlink()
    #     return res

    # def th_sync_b2b_dividing(self, res):
    #     vals = {}
    #     try:
    #         server_api = self.env['th.api.server'].search([('state', '=', 'deploy'), ('th_type', '=', 'aff')], limit=1, order='id desc')
    #         if not server_api:
    #             raise ValidationError('Không tìm thấy server!')
    #
    #         if not res:
    #             raise ValidationError('Không tìm thấy res!')
    #
    #         result_apis = xmlrpc.client.ServerProxy('{}/xmlrpc/2/object'.format(server_api.th_url_api))
    #         db = server_api.th_db_api
    #         uid_api = server_api.th_uid_api
    #         password = server_api.th_password
    #         for rec in res:
    #             vals = {
    #                 'name': rec.name,
    #                 'th_dividing_ring_samp_id': rec.id,
    #                 'th_is_partner_dividing': rec.th_is_partner_dividing,
    #                 'th_origin_id': rec.th_origin_id.th_origin_b2b_id,
    #             }
    #             if not rec.th_dividing_ring_b2b_id and not self._context.get('is_delete'):
    #                 dividing_ring = result_apis.execute_kw(db, uid_api, password, 'th.dividing.ring', 'create', [vals])
    #                 rec.with_context(th_test_import=True).write({'th_dividing_ring_b2b_id': dividing_ring})
    #             else:
    #                 if not self._context.get('is_delete'):
    #                     dividing_ring = result_apis.execute_kw(db, uid_api, password, 'th.dividing.ring', 'write', [[rec.th_dividing_ring_b2b_id], vals])
    #                 else:
    #                     dividing_ring = result_apis.execute_kw(db, uid_api, password, 'th.dividing.ring', 'unlink', [[rec.th_dividing_ring_b2b_id]])
    #     except Exception as e:
    #         print(e)
    #         self.env['th.log.api'].create({
    #             'state': 'error',
    #             'th_model': str(self._name),
    #             'th_description': str(e),
    #             'th_record_id': str(res.ids),
    #             'th_input_data': str(vals),
    #             'th_function_call': str('th_sync_b2b_dividing'),
    #         })
    #         return
