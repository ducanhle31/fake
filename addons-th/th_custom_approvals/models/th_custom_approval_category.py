# -*- coding: utf-8 -*-
from odoo import api, fields, models, tools, _
from odoo.exceptions import ValidationError
from odoo.modules.module import get_module_resource
import base64

CATEGORY_SELECTION = [
    ('required', 'Bắt buộc'),
    ('optional', 'Tùy chọn'),
    ('no', 'Không')]


class ThCustomApprovalCategory(models.Model):
    _name = 'th.custom.approval.category'
    _description = 'Danh mục phê duyệt'
    _order = 'th_sequence, id'

    _check_company_auto = True

    def _get_default_image(self):
        default_image_path = get_module_resource('th_custom_approvals', 'static/src/img', 'clipboard-check-solid.svg')
        if default_image_path and tools.file_path(default_image_path):
            try:
                return base64.b64encode(open(default_image_path, 'rb').read())
            except:
                return False
        return False

    name = fields.Char(string="Tên", translate=True, required=True)
    company_id = fields.Many2one(
        'res.company', 'Công ty', copy=False,
        required=True, index=True, default=lambda s: s.env.company)
    active = fields.Boolean(default=True)
    th_sequence = fields.Integer(string="Thứ tự")
    th_description = fields.Char(string="Mô tả", translate=True)
    th_image = fields.Binary(string='Hình ảnh', default=_get_default_image)
    
    th_has_date = fields.Selection(CATEGORY_SELECTION, string="Có ngày", default="no", required=True)
    th_has_period = fields.Selection(CATEGORY_SELECTION, string="Giai đoạn", default="no", required=True)
    th_has_quantity = fields.Selection(CATEGORY_SELECTION, string="Số lượng", default="no", required=True)
    th_has_amount = fields.Selection(CATEGORY_SELECTION, string="Tổng tiền", default="no", required=True)
    th_has_reference = fields.Selection(
        CATEGORY_SELECTION, string="Mã tham chiếu", default="no", required=True,
        help="Một tham chiếu bổ sung nên được chỉ định trong yêu cầu.")
    th_has_partner = fields.Selection(CATEGORY_SELECTION, string="Danh bạ", default="no", required=True)
    th_has_payment_method = fields.Selection(CATEGORY_SELECTION, string="Ph.thức thanh toán", default="no", required=True)
    th_has_location = fields.Selection(CATEGORY_SELECTION, string="Địa điểm", default="no", required=True)
    th_has_product = fields.Selection(
        CATEGORY_SELECTION, string="Sản phẩm", default="no", required=True,
        help="Sản phẩm bổ sung cần được chỉ định trong yêu cầu.")
    
    th_requirer_document = fields.Selection(
        [('required', 'Bắt buộc'), ('optional', 'Tùy chọn')], 
        string="Tài liệu", default="optional", required=True)
    th_approval_minimum = fields.Integer(string="Phê duyệt tối thiểu", default=1, required=True)
    th_invalid_minimum = fields.Boolean(compute='_compute_invalid_minimum')
    th_invalid_minimum_warning = fields.Char(compute='_compute_invalid_minimum')
    th_approval_type = fields.Selection( [('purchase', 'Tạo RFQ'), ('it_system', 'Hệ thống IT')],
        string="Loại phê duyệt",
        help="Cho phép định nghĩa các tài liệu bạn muốn tạo khi yêu cầu được duyệt.")

    th_template = fields.Binary("Template")
    th_template_name = fields.Char("File name")
    th_sector_id = fields.Many2one('th.approval.sector.ce', string='Lĩnh vực')
    

    th_manager_approval = fields.Selection(
        [('approver', 'Là người duyệt'), ('required', 'Là người duyệt bắt buộc')],
        string="Quản lý nhân viên",
        help="Cách quản lý nhân viên tương tác với loại phê duyệt này.")
    
    th_user_ids = fields.Many2many('res.users', compute='_compute_user_ids', string="Người duyệt")
    th_approver_ids = fields.One2many(
        'th.custom.approval.category.approver', 'th_category_id', string="Người duyệt")
    th_approver_sequence = fields.Boolean('Duyệt theo thứ tự?', 
        help="Nếu chọn, người duyệt phải duyệt theo thứ tự (lần lượt).")
    
    th_request_to_validate_count = fields.Integer(
        "Số yêu cầu cần xác thực", compute="_compute_request_to_validate_count")
    
    th_automated_sequence = fields.Boolean('Tạo mã tự động?',
        help="Nếu chọn, Yêu cầu phê duyệt sẽ có tên tự động dựa trên mã đã cho.")
    th_sequence_code = fields.Char(string="Mã")
    th_sequence_id = fields.Many2one('ir.sequence', 'Chuỗi tham chiếu',
        copy=False, check_company=True)

    def _compute_request_to_validate_count(self):
        domain = [('th_request_status', '=', 'pending'), ('th_approver_ids.th_user_id', '=', self.env.user.id)]
        requests_data = self.env['th.custom.approval.request']._read_group(domain, ['th_category_id'], ['th_category_id'])
        requests_mapped_data = dict((data['th_category_id'][0], data['th_category_id_count']) for data in requests_data)
        for category in self:
            category.th_request_to_validate_count = requests_mapped_data.get(category.id, 0)

    @api.depends_context('lang')
    @api.depends('th_approval_minimum', 'th_approver_ids', 'th_manager_approval')
    def _compute_invalid_minimum(self):
        for record in self:
            if record.th_approval_minimum > len(record.th_approver_ids) + int(bool(record.th_manager_approval)):
                record.th_invalid_minimum = True
            else:
                record.th_invalid_minimum = False
            record.th_invalid_minimum_warning = record.th_invalid_minimum and _('Số duyệt tối thiểu vượt quá tổng số người duyệt mặc định.')

    @api.depends('th_approver_ids')
    def _compute_user_ids(self):
        for record in self:
            record.th_user_ids = record.th_approver_ids.th_user_id

    @api.constrains('th_approval_minimum', 'th_approver_ids')
    def _constrains_approval_minimum(self):
        for record in self:
            if record.th_approval_minimum < len(record.th_approver_ids.filtered('th_required')):
                raise ValidationError(_('Số duyệt tối thiểu phải lớn hơn hoặc bằng tổng số người duyệt bắt buộc.'))

    @api.constrains('th_approver_ids')
    def _constrains_approver_ids(self):
        for record in self:
            if len(record.th_approver_ids) != len(record.th_approver_ids.th_user_id):
                raise ValidationError(_('Một người dùng không được xuất hiện nhiều lần trong danh sách người duyệt.'))

    @api.constrains('th_approver_sequence', 'th_approval_minimum')
    def _constrains_approver_sequence(self):
        if any(a.th_approver_sequence and not a.th_approval_minimum for a in self):
            raise ValidationError(_('Chỉ có thể kích hoạt thứ tự duyệt khi có ít nhất 1 người duyệt tối thiểu.'))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('th_automated_sequence'):
                sequence = self.env['ir.sequence'].create({
                    'name': _('Chuỗi') + ' ' + vals['th_sequence_code'],
                    'padding': 5,
                    'prefix': vals['th_sequence_code'],
                    'company_id': vals.get('company_id'),
                })
                vals['th_sequence_id'] = sequence.id
        return super().create(vals_list)

    def write(self, vals):
        if 'th_sequence_code' in vals:
            for approval_category in self:
                sequence_vals = {
                    'name': _('Chuỗi') + ' ' + vals['th_sequence_code'],
                    'padding': 5,
                    'prefix': vals['th_sequence_code'],
                }
                if approval_category.th_sequence_id:
                    approval_category.th_sequence_id.write(sequence_vals)
                else:
                    sequence_vals['company_id'] = vals.get('company_id', approval_category.company_id.id)
                    sequence = self.env['ir.sequence'].create(sequence_vals)
                    approval_category.th_sequence_id = sequence
        if 'company_id' in vals:
            for approval_category in self:
                if approval_category.th_sequence_id:
                    approval_category.th_sequence_id.company_id = vals.get('company_id')
        
        res = super(ThCustomApprovalCategory, self).write(vals)

        # Đồng bộ người duyệt từ loại phê duyệt sang các phiếu phê duyệt tương ứng
        if any(field in vals for field in ('th_approver_ids', 'th_manager_approval')):
            for category in self:
                approvers_config = {approver.th_user_id.id: approver.th_required for approver in category.th_approver_ids}

                last_id = 0
                batch_size = 500

                while True:
                    requests = self.env['th.custom.approval.request'].sudo().search([
                        ('th_category_id', '=', category.id),
                        ('th_request_status', 'in', ['new', 'pending']),
                        ('id', '>', last_id),
                    ], order='id', limit=batch_size)

                    if not requests:
                        break

                    for req in requests:
                        original_status = req.th_request_status

                        manager_user_id = False
                        if category.th_manager_approval == 'required' and req.th_request_owner_id:
                            employee = self.env['hr.employee'].sudo().search(
                                [('user_id', '=', req.th_request_owner_id.id)],
                                limit=1)
                            manager_user_id = employee.parent_id.user_id.id if employee and employee.parent_id and employee.parent_id.user_id else False

                        approver_commands = []
                        existing_approvers = {approver.th_user_id.id: approver for approver in req.th_approver_ids}

                        for user_id, required in approvers_config.items():
                            existing_approver = existing_approvers.get(user_id)

                            if existing_approver:
                                if existing_approver.th_required != required:
                                    approver_commands.append((1, existing_approvers[user_id].id, {'th_required': required}))
                            else:
                                approver_commands.append(
                                    (0, 0, {'th_user_id': user_id, 'th_required': required, 'th_status': 'new'}))

                        if manager_user_id:
                            existing_manager = existing_approvers.get(manager_user_id)
                            if existing_manager:
                                if not existing_manager.th_required:
                                    approver_commands.append(
                                        (1, existing_approvers[manager_user_id].id, {'th_required': True}))
                            else:
                                approver_commands.append(
                                    (0, 0, {'th_user_id': manager_user_id, 'th_required': True, 'th_status': 'new'}))

                        for existing_user_id, approver in existing_approvers.items():
                            if existing_user_id not in approvers_config and existing_user_id != manager_user_id:
                                approver_commands.append((2, approver.id))

                        req.write({'th_approver_ids': approver_commands})

                        if req.th_request_status != original_status:
                            req.write({'th_request_status': original_status})

                    last_id = requests[-1].id

        return res

    def create_request(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": "th.custom.approval.request",
            "views": [[False, "form"]],
            "context": {
                'form_view_initial_mode': 'edit',
                'default_name': _('Mới') if self.th_automated_sequence else self.name,
                'default_th_category_id': self.id,
                'default_th_sector_id': self.th_sector_id.id,
                'default_th_request_owner_id': self.env.user.id,
                'default_th_request_status': 'new'
            },
        }
