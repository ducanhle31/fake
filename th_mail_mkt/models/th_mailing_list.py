import json
from odoo import api, fields, models, _
from odoo.exceptions import UserError
from collections import defaultdict


class MailingList(models.Model):
    _inherit = ['mailing.list', 'mail.thread', 'mail.activity.mixin']
    _name = 'mailing.list'

    th_ownership_unit_id = fields.Many2one(
        'th.ownership.unit',
        string='Đơn vị sở hữu',
    )
    th_source = fields.Selection(
        [
            ('apm', 'APM'),
            ('crm', 'CRM'),
            ('srm', 'SRM'),
            ('prm', 'PRM'),
            ('manual', 'Thủ công'),
        ],
        string='Nguồn dữ liệu',
        default='manual', tracking=True
    )
    th_team_id = fields.Many2one(
        'th.mailing.team',
        string='Nhóm gửi mail',
        tracking=True
    )
    th_team_id_domain = fields.Char(string='Domain team theo đơn vị sở hữu', compute='_compute_th_team_domain')

    # lọc đội nhóm theo đơn vị sở hữu
    @api.depends('th_ownership_unit_id')
    def _compute_th_team_domain(self):
        user = self.env.user

        for record in self:
            domain = []

            if record.th_ownership_unit_id:
                domain += [
                    ('th_ownership_unit_id', '=', record.th_ownership_unit_id.id),
                    '|',
                    ('th_member_ids', 'in', [user.id]),
                    ('th_team_leader_id', '=', user.id),
                ]

            record.th_team_id_domain = json.dumps(domain)

    def _get_mailing_team_for_user(self, user_id):
        """
        Tìm đội nhóm mailing của user
        """
        if not user_id:
            return self.env['th.mailing.team']

        team = self.env['th.mailing.team'].search([
            ('th_member_ids', 'in', [user_id])
        ], limit=1)

        if not team:
            team = self.env['th.mailing.team'].search([
                ('th_team_leader_id', '=', user_id)
            ], limit=1)

        return team



    def th_check_deduplicate(self):
        """
        Loại trừ các contact trùng lặp trong danh sách mail
        Trả về số lượng contact bị xóa
        """
        if not self.contact_ids:
            raise UserError(_("Danh sách mail không có contact nào."))

        # Lấy tất cả email địa chỉ
        email_dict = defaultdict(list)
        for contact in self.contact_ids:
            email = contact.email.lower().strip() if contact.email else None
            if email:
                email_dict[email].append(contact)

        # Tìm các contact trùng lặp
        duplicates_to_remove = []
        affected_emails = []

        for email, contacts in email_dict.items():
            if len(contacts) > 1:
                # Giữ lại contact đầu tiên, xóa các contact khác
                for contact in contacts[1:]:
                    duplicates_to_remove.append(contact.id)
                    affected_emails.append(email)

        # Nếu có contact trùng
        if duplicates_to_remove:
            # Thực hiện xóa
            self.env['mailing.contact'].browse(duplicates_to_remove).unlink()
            # Add log note
            self.message_post(
                body=_("Đã xóa {} contact trùng lặp với các email: {}").format(
                    len(duplicates_to_remove),
                    ', '.join(set(affected_emails)),
                ),
                subtype_xmlid="mail.mt_note"
            )
            return len(duplicates_to_remove)
        else:
            return 0

    def th_action_deduplicate(self):
        count = self.th_check_deduplicate()
        notification = {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Loại trừ trùng lặp'),
                'message': _('Đã loại trừ {} contact trùng lặp.').format(count),
                'type': 'success',
                'sticky': False,
            }
        }
        # Reload lại view để cập nhật số lượng
        return [
            notification,
            {'type': 'ir.actions.client', 'tag': 'reload'},
        ]

    # check không cho trùng name mail.list
    @api.constrains('name')
    def th_check_unique_name(self):
        for rec in self:
            if rec.name and self.search_count([('name', '=', rec.name), ('id', '!=', rec.id)]) > 0:
                raise UserError(_("Tên danh sách mail '%s' đã tồn tại!") % rec.name)
