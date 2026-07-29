from odoo import api, fields, models, _

from pytz import timezone, UTC

class ThCareHistory(models.TransientModel):
    _name = "th.care.history"
    _description = "Lịch sử chăm sóc"

    name = fields.Char(string="Tên cơ hội", compute='_compute_preview', readonly=True)
    th_crm_lead_old_id = fields.Many2one(comodel_name="crm.lead", string="Cơ hội gốc")
    th_crm_lead_new_id = fields.Many2one(comodel_name="crm.lead", string="Cơ hội mới")
    preview = fields.Html(compute='_compute_preview',
                          sanitize=False,
                          sanitize_tags=False,
                          sanitize_attributes=False,
                          sanitize_style=False,
                          sanitize_form=False,
                          strip_style=False,
                          strip_classes=False)
    user_id = fields.Many2one("res.users", string="Người phụ trách", readonly=True)

    @api.depends('th_crm_lead_old_id')
    def _compute_preview(self):
        for rec in self:
            name, preview, user_id = self.th_check_message(rec)
            rec.preview = preview
            rec.name = name
            rec.user_id = user_id

    def th_check_message(self, rec):
        preview = ''
        name = ''
        user_id = False
        if not self._context.get('sync_b2b', False):
            th_crm_lead_old_id = rec.th_crm_lead_old_id
        else:
            th_crm_lead_old_id = self.env['crm.lead'].search([('id', '=', rec.get('th_crm_lead_source_id', False))])

        if not th_crm_lead_old_id:
            return False
        th_crm_lead_old_id = th_crm_lead_old_id.sudo()
        name += th_crm_lead_old_id.name
        user_id += th_crm_lead_old_id.user_id.id
        message = self.env['mail.message'].sudo().search(
            [('res_id', '=', th_crm_lead_old_id.id), ('model', '=', 'crm.lead')], order='id asc')
        for mes in message:
            mes_date = UTC.localize(mes.date).astimezone(timezone(self.env.user.tz or 'Asia/Ho_Chi_Minh')).replace(
                tzinfo=None)
            if self.env.ref('crm.mt_lead_create').id == mes.subtype_id.id:
                preview = f"<b>{mes.author_id.name}</b>: tạo cơ hội vào <i>{mes_date}</i><br/>" + preview
            elif self.env.ref('mail.mt_note').id == mes.subtype_id.id or self.env.ref(
                    'crm.mt_lead_stage').id == mes.subtype_id.id:
                if not mes.body and mes.tracking_value_ids:
                    add_mes = ""
                    if mes.tracking_value_ids:
                        add_mes += f"<b>{mes.author_id.name}</b>: vào <i>{mes_date}</i> đã cập nhật<br/>"
                    for track in mes.tracking_value_ids:
                        if track.field_type in ["many2one", "many2many", "char", "selection"]:
                            add_mes += f"{track.field_desc}: {track.old_value_char if track.old_value_char else 'Không'} --> {track.new_value_char if track.new_value_char else 'Không'}<br/>"
                        elif track.field_type in ["date", "datetime"]:
                            old_val = track.old_value_datetime.astimezone(timezone(self.env.user.tz or 'Asia/Ho_Chi_Minh')).strftime("%Y-%m-%d %H:%M:%S") if track.old_value_datetime else "Không"
                            new_val = track.new_value_datetime.astimezone(timezone(self.env.user.tz or 'Asia/Ho_Chi_Minh')).strftime("%Y-%m-%d %H:%M:%S") if track.new_value_datetime else "Không"
                            add_mes += f"{track.field_desc}: {old_val} --> {new_val}<br/>"
                        elif track.field_type in ["float"]:
                            add_mes += f"{track.field_desc}: {track.old_value_float if track.old_value_float else 'Không'} --> {track.new_value_float if track.new_value_float else 'Không'}<br/>"
                        elif track.field_type in ["integer"]:
                            add_mes += f"{track.field_desc}: {track.old_value_integer if track.old_value_integer else 'Không'} --> {track.new_value_integer if track.new_value_integer else 'Không'}<br/>"
                        elif track.field_type in ["text"]:
                            add_mes += f"{track.field_desc}: {track.old_value_text if track.old_value_text else 'Không'} --> {track.new_value_text if track.new_value_text else 'Không'}<br/>"
                    if add_mes:
                        preview = f"{add_mes}<br/>" + preview
                else:
                    preview = f"<b>{mes.author_id.name}</b>: vào <i>{mes_date}</i> đã ghi chú {mes.body} <br/>" + preview
            # elif self.env.ref('crm.mt_lead_stage').id == mes.subtype_id.id:
            #     add_mes = ""
            #     if mes.tracking_value_ids:
            #         add_mes += f"<b>{mes.author_id.name}</b>: vào <i>{mes.date}</i> đã cập nhật<br/>"
            #     for track in mes.tracking_value_ids:
            #         if track.field_type in ["many2one", "many2many", "char", "selection"]:
            #             add_mes += f"{track.field_desc}: {track.old_value_char if track.old_value_char else 'Không'} --> {track.new_value_char if track.new_value_char else 'Không'}<br/>"
            #         elif track.field_type in ["date", "datetime"]:
            #             add_mes += f"{track.field_desc}: {track.old_value_datetime if track.old_value_datetime else 'Không'} --> {track.new_value_datetime if track.new_value_datetime else 'Không'}<br/>"
            #         elif track.field_type in ["float"]:
            #             add_mes += f"{track.field_desc}: {track.old_value_float if track.old_value_float else 'Không'} --> {track.new_value_float if track.new_value_float else 'Không'}<br/>"
            #         elif track.field_type in ["integer"]:
            #             add_mes += f"{track.field_desc}: {track.old_value_integer if track.old_value_integer else 'Không'} --> {track.new_value_integer if track.new_value_integer else 'Không'}<br/>"
            #         elif track.field_type in ["text"]:
            #             add_mes += f"{track.field_desc}: {track.old_value_text if track.old_value_text else 'Không'} --> {track.new_value_text if track.new_value_text else 'Không'}<br/>"
            #     if add_mes:
            #         preview = f"{add_mes}<br/>" + preview
            elif self.env.ref("mail.mt_comment").id == mes.subtype_id.id:
                preview = f"<b>{mes.author_id.name}</b>: vào <i>{mes_date}</i> đã gửi thư {mes.body} <br/>" + preview
        return name, preview, user_id
