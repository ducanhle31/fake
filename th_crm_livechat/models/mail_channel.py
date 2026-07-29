from odoo import models, _, fields
from odoo.tools import html2plaintext


class MailChannel(models.Model):
    _inherit = 'mail.channel'

    th_utm_medium = fields.Char('website')
    th_utm_source = fields.Char('website')
    th_utm_campaign = fields.Char('website')

    def execute_command_lead(self, **kwargs):
        partner = self.env.user.partner_id
        key = kwargs['body']
        if key.strip() == '/lead':
            msg = _('Create a new lead (/lead lead title)')
        else:
            lead = self._convert_visitor_to_lead(partner, key)
            msg = _(
                'Created a new lead: %s',
                lead._get_html_link(),
            )
        self._send_transient_message(partner, msg)

    def _convert_visitor_to_lead(self, partner, key):
        customers = self.env['res.partner']
        th_university_id = self.sudo().livechat_channel_id.th_origin_id.id
        utm_source = self.env.ref('crm_livechat.utm_source_livechat', raise_if_not_found=False)
        list_str = key.split(',')

        name = ''
        email = ''
        phone = ''
        contact_id = False

        for val in list_str:
            if '/' not in val and not html2plaintext(val).isdigit() and '@' not in val:
                name = html2plaintext(val)

            if '@' in val:
                email = html2plaintext(val)

            if html2plaintext(val).isdigit():
                phone = html2plaintext(val)

        same_mail_channel = self.env['crm.lead'].search([('th_uuid_mail_channel', '=', self.uuid)])
        if same_mail_channel:
            same_mail_channel.sudo().write({
                'name': html2plaintext(list_str[0][5:]),
                'description': self._get_channel_history(),
                'user_id': partner.user_ids.id if partner else False,
            })
            return same_mail_channel

        customers = customers.sudo().search(['&', '|', ('email', '=', email), ('name', '=', name), ('phone', '=', phone)], limit=1, order='id DESC')

        if email != '' or phone != '' and not customers:
            name = name if name != '' else phone if phone != '' else email
            contact_id = self.env['res.partner'].sudo().create({
                'name': name,
                'phone': phone,
                'email': email,
            }).id

        create_values = {
            'name': html2plaintext(list_str[0][5:]),
            'partner_id': customers.id if customers else contact_id,
            'user_id': partner.user_ids.id if partner else False,
            'team_id': False,
            'th_description': self._get_channel_history(),
            'referred': partner.name,
            'source_id': utm_source and utm_source.id,
            'th_origin_id': th_university_id,
            'th_uuid_mail_channel': self.uuid
        }

        store = self.sudo().livechat_channel_id.th_store_livechat
        if store == 'crm':
            return self.env['crm.lead'].with_context(livechat=True).create(create_values)

        elif store == 'prm':
            pass

        elif store == 'vmc':
            pass

        else:
            return self.env['crm.lead'].with_context(livechat=True).create(create_values)
