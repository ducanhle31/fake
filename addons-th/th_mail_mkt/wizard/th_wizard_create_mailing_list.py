from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from odoo.tools.safe_eval import safe_eval
import re

EMAIL_RE = re.compile(r"[^@ \t\r\n]+@[^@ \t\r\n]+\.[^@ \t\r\n]+")



class ThWizardCreateMailingList(models.TransientModel):
    _name = 'th.wizard.create.mailing.list'
    _description = 'Wizard tạo danh sách mail từ nguồn dữ liệu'

    th_source = fields.Selection([
        ('apm', 'APM'), ('crm', 'CRM'), ('srm', 'SRM'), ('prm', 'PRM'),
    ], string='Nguồn dữ liệu', required=True)

    th_model_id = fields.Many2one(
        'ir.model', string='Model nguồn', required=True,
        domain="[('model', 'not like', 'transient'), ('transient', '=', False), ('is_mailing_enabled', '=', True)]"
    )
    th_model_name = fields.Char(related='th_model_id.model', readonly=True)

    name = fields.Char(string='Tên danh sách mail', required=True)

    th_list_id = fields.Many2one('mailing.list', string='Kho danh sách mail')
    th_mailing_team_id = fields.Many2one('th.mailing.team', string='Nhóm', required=True)
    th_ownership_unit_id = fields.Many2one("th.ownership.unit", string="Đơn vị sở hữu")

    mailing_domain = fields.Char(string="Điều kiện lọc", default="[]")



    def _build_domain(self):
        """
        Tạo Domain
        """
        try:
            return safe_eval(self.mailing_domain or '[]')
        except Exception:
            raise UserError(_("Domain không hợp lệ."))

    def _extract_email(self, rec):
        candidates = ('email', 'email_form', 'th_customer_email', 'th_partner_email')
        for f in candidates:
            if hasattr(rec, f):
                val = getattr(rec, f)
                if val and isinstance(val, str) and EMAIL_RE.match(val.strip()):
                    return val.strip()

        if hasattr(rec, 'partner_id') and rec.partner_id.email:
            val = rec.partner_id.email
            if val and isinstance(val, str) and EMAIL_RE.match(val.strip()):
                return val.strip()
        return None

    def action_create_mailing_list(self):
        """
        Tạo danh sách mail
        """
        self.ensure_one()
        if not self.th_source:
            raise ValidationError(_('Không được để trống Nguồn dữ liệu.'))

        Model = self.env[self.th_model_id.model]
        domain = self._build_domain()

        records = Model.sudo().search(domain)
        if not records:
            raise UserError(_('Không có bản ghi nào thỏa điều kiện.'))

        emails = set()
        candidate_fields = ('email', 'email_form', 'th_customer_email', 'th_partner_email')

        for rec in records:
            email_val = None

            for field_name in candidate_fields:
                if field_name in rec:
                    val = rec[field_name]
                    if val and isinstance(val, str):
                        val = val.strip()
                        if EMAIL_RE.match(val):
                            email_val = val
                            break

            if not email_val and 'partner_id' in rec and rec.partner_id and rec.partner_id.email:
                val = rec.partner_id.email
                if val and isinstance(val, str):
                    val = val.strip()
                    if EMAIL_RE.match(val):
                        email_val = val

            # Chỉ cần add email, name sẽ xử lý về sau từ res.partner
            if email_val:
                emails.add(email_val)

        if not emails:
            raise UserError(_('Không tìm thấy email hợp lệ.'))

        email_list = list(emails)
        Contact = self.env['mailing.contact']
        Partner = self.env['res.partner']

        # Tìm contact đã tồn tại
        existing_contacts = Contact.search([('email', 'in', email_list)])
        existing_emails = {c.email for c in existing_contacts if c.email}

        # Lấy name từ partner
        partners = Partner.search([('email', 'in', email_list)])
        partner_name_map = {p.email: p.name for p in partners if p.email}

        # Chuẩn bị dữ liệu tạo contact mới
        contacts_to_create_vals = []
        for email in email_list:
            if email not in existing_emails:
                contact_name = partner_name_map.get(email) or email
                contacts_to_create_vals.append({
                    'name': contact_name,
                    'email': email,
                })

        newly_created_contacts = self.env['mailing.contact']
        if contacts_to_create_vals:
            newly_created_contacts = Contact.create(contacts_to_create_vals)

        mailing_list = self.th_list_id or self.env['mailing.list'].create({
            'name': self.name,
            'th_ownership_unit_id': self.th_ownership_unit_id.id,
            'th_source': self.th_source,
            'th_team_id': self.th_mailing_team_id.id,
        })

        all_contact_ids = existing_contacts.ids + newly_created_contacts.ids
        if all_contact_ids:
            commands = [(4, cid) for cid in all_contact_ids]
            mailing_list.write({'contact_ids': commands})

        return {
            'type': 'ir.actions.act_window',
            'name': _('Danh sách mail: %s') % mailing_list.name,
            'res_model': 'mailing.list',
            'res_id': mailing_list.id,
            'view_mode': 'form',
            'target': 'current',
        }
