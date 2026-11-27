from odoo.exceptions import AccessError
from odoo import fields, models, api
from datetime import date

class ThStudentProfile(models.Model):
    _inherit = "th.student.profile"

    # def _th_domain_place_of_birth(self):
    #     state_id = self.env['res.country.state'].search([]).filtered(lambda u: u.country_id == self.env.ref('base.vn'))
    #     return [('id', 'in', state_id.ids)]

    # def _th_module_crm(self):
    #     crm_origin_ids = self.env.ref('th_setup_parameters.th_crm_module')
    #     return [('th_module_ids', 'in', crm_origin_ids.ids)]

    th_profile_batches_id = fields.Many2one(comodel_name="th.profile.batches", tracking=True, string="Đợt bàn giao")
    th_partner_id = fields.Many2one(comodel_name="res.partner", string="Hồ sơ của", index=True, required=True)
    th_date_of_receipt = fields.Date(string="Ngày nhận HS-TVTS", tracking=True)
    th_code_getfly = fields.Char(string="Mã KH Getfly", copy=False)
    th_last_check = fields.Datetime(string="Liên hệ lần cuối", default=lambda self: fields.Datetime.now(),
                                    tracking=True)
    th_calling_status_id = fields.Many2one(comodel_name="th.calling.status", string="Tình trạng gọi hồ sơ",
                                           tracking=True)
    th_handover_list_id = fields.Many2one('th.profile.handover.session', copy=False, string="Xét duyệt bàn giao hồ sơ")
    th_handover_session = fields.Char(string="Đợt bàn giao hồ sơ", compute="get_handover_session_name", copy=False)
    th_check_handover = fields.Boolean(string='Chờ bàn giao', copy=False)
    th_selected_handover = fields.Boolean(string='Hồ sơ được chọn', copy=False)
    th_partner_name = fields.Char(string='Họ và tên', related='th_partner_id.name')
    th_partner_phone = fields.Char(string='SĐT', related='th_partner_id.phone')
    th_partner_phone2 = fields.Char(string='SĐT2', related='th_partner_id.th_phone2')
    th_partner_email = fields.Char(string='Email', related='th_partner_id.email')
    th_partner_birthday = fields.Date(string='Ngày tháng năm sinh', related='th_partner_id.th_birthday', store=True)
    th_customer_code_gf = fields.Char(string="Mã Khách Hàng Getfly")
    th_check_dup_profile = fields.Boolean(string="Check hồ sơ trùng")
    th_handover_status = fields.Selection(selection='_get_new_th_handover_status',
                                          string="Tình trạng bàn giao",
                                          tracking=True,
                                          )
    th_storage = fields.Boolean(string='Lưu trữ', default=False)
    
    @api.model
    def _get_new_th_handover_status(self):

        selection = [('not_handed', 'Chưa bàn giao'),
                    ('handed_over', 'Đã bàn giao'),
                    ('handing_over', 'Chờ bàn giao')]

        return selection

    def change_handover_status(self):
        th_date_of_delivery = self.th_handover_list_id.th_date_of_delivery or date.today()

        # Cập nhật tất cả các bản ghi có th_handover_status khác 'handed_over'
        self.sudo().write({
            'th_handover_status': 'handed_over',
            'th_check_handover': True,
            'th_date_of_delivery': th_date_of_delivery,
        })
        return True

    def return_handover_status(self):
        handed_over_profiles = self.filtered(
            lambda profile: profile.th_handover_status == 'handed_over'
        )
        if handed_over_profiles:
            handed_over_profiles.write({
                'th_handover_status': 'handing_over',
                'th_date_of_delivery': False,
                'th_check_handover': False,
            })

    def th_action_select_profile_handover(self):
        self.write({'th_selected_handover': True})

    def th_action_cancel_select_profile_handover(self):
        self.write({
            'th_selected_handover': False,
            'th_handover_list_id': False,
        })

    @api.model
    def get_selection_label(self, selection_value):
        # Lấy thông tin chi tiết về field selection
        selection_info = self.fields_get(allfields=['th_gender', 'th_profile_status', 'th_handover_status'])
        selection_values = (selection_info['th_gender']['selection'] +
                            selection_info['th_profile_status']['selection'] +
                            selection_info['th_handover_status']['selection'])

        # Tìm giá trị chuỗi tương ứng với giá trị key
        for key, label in selection_values:
            if key == selection_value:
                return label
        return None

    @api.onchange('th_handover_status')
    def onchange_th_date_of_delivery(self):
        for rec in self:
            if rec.th_handover_status == 'handed_over':
                rec.update({
                    'th_date_of_delivery': date.today(),
                    'th_check_handover': True,
                    'th_selected_handover': True,
                })
            else:
                rec.update({
                    'th_date_of_delivery': False,
                    'th_check_handover': False,
                    'th_selected_handover': False,
                    'th_handover_list_id': False,
                })

    @api.depends('th_handover_list_id')
    def get_handover_session_name(self):
        for rec in self:
            if rec.th_handover_list_id and rec.th_handover_status == 'handed_over':
                rec.th_handover_session = rec.th_handover_list_id.name
            else:
                rec.th_handover_session = None

    def action_archive(self):
        if not self.env.user.has_group('th_pms.th_group_leader_pms'):
            raise AccessError("Bạn không có quyền thực hiện chức năng này.")

        self.with_context(
            tracking_disable=True,
            archive_action=True
        ).write({'th_storage': True})

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Thành công',
                'message': f'Đã đưa hồ sơ vào kho lưu trữ',
                'type': 'success',
                'sticky': False,
                'next': {
                    'type': 'ir.actions.client',
                    'tag': 'reload',
                },
            }
        }

    def action_unarchive(self):
        if not self.env.user.has_group('th_pms.th_group_leader_pms'):
            raise AccessError("Bạn không có quyền thực hiện chức năng này.")

        self.with_context(
            tracking_disable=True,
            archive_action=True
        ).write({'th_storage': False})

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Thành công',
                'message': f'Đã lấy hồ sơ ra khỏi kho lưu trữ',
                'type': 'success',
                'sticky': False,
                'next': {
                    'type': 'ir.actions.client',
                    'tag': 'reload',
                },
            }
        }

    def get_view(self, view_id=None, view_type='form', **options):
        if (
            self.env.context.get("from_archive_view")
            and not self.env.user.has_group("th_pms.th_group_leader_pms")
        ):
            raise AccessError("Bạn không có quyền truy cập kho lưu trữ.")
        return super().get_view(view_id=view_id, view_type=view_type, **options)
