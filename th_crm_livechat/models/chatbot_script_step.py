from odoo import _, api, models, fields
from odoo.exceptions import ValidationError
from odoo.fields import Command
from odoo.http import request
from odoo.osv import expression
from odoo.tools import html2plaintext, is_html_empty, email_normalize, plaintext2html

from collections import defaultdict
from markupsafe import Markup


class ChatbotScriptStep(models.Model):
    _inherit = 'chatbot.script.step'
    th_is_question_name = fields.Boolean('Ask name')
    th_is_question_major = fields.Boolean('Ask Major')

    # Step answer lấy thông tin các trường người dùng đã nhập
    def _process_answer(self, mail_channel, message_body):
        self.ensure_one()

        user_text_answer = html2plaintext(message_body)
        if self.step_type == 'question_email' and not email_normalize(user_text_answer):
            # if this error is raised, display an error message but do not go to next step
            raise ValidationError(_('"%s" is not a valid email.', user_text_answer))

        # các trường thông tin thỏa mãn yêu cầu sẽ được lưu vào chatbot_message để có thể lấy ra được
        if self.step_type in ['question_email', 'question_phone'] \
                or (self.step_type in ['free_input_single'] and self.th_is_question_name) \
                or (self.step_type in ['question_selection'] and self.th_is_question_major):
            chatbot_message = self.env['chatbot.message'].search([
                ('mail_channel_id', '=', mail_channel.id),
                ('script_step_id', '=', self.id),
            ], limit=1)

            if chatbot_message:
                chatbot_message.write({'user_raw_answer': message_body})
                self.env.flush_all()

        return self._fetch_next_step(mail_channel.chatbot_message_ids.user_script_answer_id)

    # Lấy data từ function _process_answer
    def _chatbot_prepare_customer_values(self, mail_channel, create_partner=True, update_partner=True):
        user_is_public = self.env.user._is_public()
        user_inputs = mail_channel._chatbot_find_customer_values_in_messages({
            'question_email': 'email',
            'question_phone': 'phone',
            'free_input_single': 'name',
            'question_selection': 'major',
        })
        partner = False
        input_email = user_inputs.get('email', False)
        input_phone = user_inputs.get('phone', False)
        input_name = user_inputs.get('name', False)
        input_major = user_inputs.get('major', '')
        th_university_id = self.sudo().chatbot_script_id.th_origin_id.id
        th_major_id = self.sudo().chatbot_script_id.th_origin_id.th_university_major_ids.th_major_id.search([('name', '=', input_major)]).id
        th_major_ids = False

        domain = [('th_origin_id', '=', th_university_id), ('th_major_ids', 'not in', [th_major_id]), ('phone', '=', input_phone)]
        lead_crm_exist = self.env['crm.lead'].search(domain)

        if user_is_public and (create_partner or (input_name or (input_phone or input_email))):
            if input_email and not input_phone:
                partner = self.env['res.partner'].sudo().search(['&', ('email', '=', input_email), ('active', '=', True)])
            elif input_phone and not input_email:
                partner = self.env['res.partner'].sudo().search(['&', ('phone', '=', input_phone), ('active', '=', True)])
            elif input_email and input_phone:
                partner = self.env['res.partner'].sudo().search(['&', ('phone', '=', input_phone), ('active', '=', True)])
                if partner:
                    partner.sudo().write({
                        'phone': partner.phone if partner.phone else input_phone,
                        'email': partner.email if partner.email else input_email,
                    })

            if not partner:
                partner = self.env['res.partner'].create({
                    'name': input_name or input_email or input_phone,
                    'email': input_email,
                    'phone': input_phone,
                })
        elif not user_is_public:
            partner = self.env.user.partner_id
            if update_partner:
                # update email/phone value from partner if not set
                update_values = {}
                if input_email and not partner.email:
                    update_values['email'] = input_email
                if input_phone and not partner.phone:
                    update_values['phone'] = input_phone
                if update_values:
                    partner.write(update_values)

        description = Markup('')
        if input_name:
            description += Markup('%s<strong>%s</strong><br>') % (_('Name of contact: '), input_name)
        if input_email:
            description += Markup('%s<strong>%s</strong><br>') % (_('Please contact me on: '), input_email)
        if input_phone:
            description += Markup('%s<strong>%s</strong><br>') % (_('Please call me on: '), input_phone)
        if input_phone:
            description += Markup('%s<strong>%s</strong><br>') % (_('Interested industry: '), input_major)
        if description:
            description += Markup('<br>')

        return {
            'partner': partner,
            'email': input_email,
            'phone': input_phone,
            'description': description,
            'th_major_ids': th_major_id,
            'th_origin_id': th_university_id,
            'lead_crm_exist': lead_crm_exist
        }

    def _process_step_create_lead(self, mail_channel):
        customer_values = self._chatbot_prepare_customer_values(mail_channel, create_partner=False, update_partner=True)
        odoo_utm_source = request.httprequest.cookies.get('odoo_utm_source') if request.httprequest.cookies.get('odoo_utm_source') else False
        # if customer_values['lead_crm_exist']:
        #     exit_major = customer_values['lead_crm_exist'].mapped('th_major_ids').ids
        #     return customer_values['lead_crm_exist'].sudo().write({
        #         'th_major_ids': [(customer_values['th_major_ids'])] + exit_major
        #     })

        if self.env.user._is_public() and not customer_values['partner']:
            create_values = {
                'email_from': customer_values['email'],
                'phone': customer_values['phone'],
            }
        elif customer_values['partner']:
            partner = customer_values['partner']
            create_values = {
                'partner_id': partner.id,
                'company_id': partner.company_id.id,
            }

        else:
            partner = self.env.user.partner_id
            create_values = {
                'partner_id': partner.id,
                'company_id': partner.company_id.id,
            }
        create_values.update(self._chatbot_crm_prepare_lead_values(mail_channel, customer_values['description']))

        th_affiliate_id = False
        if mail_channel.th_utm_source:
            th_affiliate_id = self.env['res.partner'].search([('th_affiliate_code', '=', mail_channel.th_utm_source)]).id

        # theo cai nay[(6)]
        create_values['th_major_ids'] = [(customer_values['th_major_ids'])] if customer_values['th_major_ids'] else False
        create_values['th_origin_id'] = customer_values['th_origin_id']
        create_values['th_uuid_mail_channel'] = mail_channel.uuid
        create_values['th_partner_referred_id'] = th_affiliate_id
        store = mail_channel.sudo().livechat_channel_id.th_store_livechat

        if store == 'crm':
            self.env['crm.lead'].with_context(livechat=True).create(create_values)

        elif store == 'prm':
            pass

        elif store == 'vmc':
            pass

        else:
            self.env['crm.lead'].with_context(livechat=True).create(create_values)

    def _chatbot_crm_prepare_lead_values(self, mail_channel, description):
        return {
            'description': description + mail_channel._get_channel_history(),
            'name': _("%s's New Lead", self.chatbot_script_id.title),
            'source_id': self.chatbot_script_id.source_id.id,
            'team_id': self.crm_team_id.id,
            'type': 'opportunity',
            'user_id': False,
        }

