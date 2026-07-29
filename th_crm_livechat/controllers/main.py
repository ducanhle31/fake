from odoo import http, _
from odoo.http import request
from odoo.addons.im_livechat.controllers.main import LivechatController


class ThLivechatController(LivechatController):
    @http.route('/im_livechat/get_session', type="json", auth='public', cors="*")
    def get_session(self, channel_id, anonymous_name, previous_operator_id=None, chatbot_script_id=None, persisted=True, **kwargs):
        user_id = None
        country_id = None
        # if the user is identifiy (eg: portal user on the frontend), don't use the anonymous name. The user will be added to session.
        if request.session.uid:
            user_id = request.env.user.id
            country_id = request.env.user.country_id.id
        else:
            # if geoip, add the country name to the anonymous name
            if request.geoip:
                # get the country of the anonymous person, if any
                country_code = request.geoip.get('country_code', "")
                country = request.env['res.country'].sudo().search([('code', '=', country_code)],
                                                                   limit=1) if country_code else None
                if country:
                    country_id = country.id

        if previous_operator_id:
            previous_operator_id = int(previous_operator_id)

        chatbot_script = False
        if chatbot_script_id:
            chatbot_script = request.env['chatbot.script'].sudo().browse(chatbot_script_id)

        values = request.env["im_livechat.channel"].with_context(lang=False).sudo().browse(
            channel_id)._open_livechat_mail_channel(
            anonymous_name,
            previous_operator_id=previous_operator_id,
            chatbot_script=chatbot_script,
            user_id=user_id,
            country_id=country_id,
            persisted=persisted
        )
        uuid = values.get('uuid', False)
        if uuid:
            mail_channel = request.env['mail.channel'].sudo().search([('uuid', '=', uuid)])
            mail_channel.sudo().write({
                'th_utm_medium': kwargs.get('odoo_utm_medium', ''),
                'th_utm_source': kwargs.get('odoo_utm_source', ''),
                'th_utm_campaign': kwargs.get('odoo_utm_campaign', ''),
            })
        return values
