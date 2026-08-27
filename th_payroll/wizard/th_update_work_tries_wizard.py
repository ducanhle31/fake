from odoo import fields, models, _
from datetime import datetime
from dateutil.relativedelta import relativedelta
from odoo.exceptions import ValidationError


class ThUpdateWorkEntries(models.TransientModel):
    _name = 'th.update.work.entries'
    _description = 'Update work entries'

    th_month = fields.Selection([('1', 'January'),
                                 ('2', 'February'),
                                 ('3', 'March'),
                                 ('4', 'April'),
                                 ('5', 'May'),
                                 ('6', 'June'),
                                 ('7', 'July'),
                                 ('8', 'August'),
                                 ('9', 'September'),
                                 ('10', 'October'),
                                 ('11', 'November'),
                                 ('12', 'December')], string='Month', required=1)
    th_year = fields.Integer(string='Year', required=1)

    def _find_work_entry_type(self):
        normal_we_id = self.env['hr.work.entry.type'].sudo().search([('code', '=', self.env["ir.config_parameter"].sudo().get_param("th_normal_att"))])
        online_we_id = self.env['hr.work.entry.type'].sudo().search([('code', '=', self.env["ir.config_parameter"].sudo().get_param("th_kiosk_att"))])
        if not normal_we_id or not online_we_id:
            return False
        return [normal_we_id.id, online_we_id.id]

    def _get_name_we_type(self, code):
        we = self.env['hr.work.entry.type'].sudo().search([('code', '=', code)], limit=1)
        return we.name if we else False

    def _get_id_we_type(self, code):
        we = self.env['hr.work.entry.type'].sudo().search([('code', '=', code)], limit=1)
        return we.id if we else False

    def update_work_entries(self):
        we_type = self._find_work_entry_type()
        if not we_type:
            return {
                'type': 'ir.actions.client',
                'tag': 'reload',
            }
        year, month = int(self.th_year), int(self.th_month)
        date_start = datetime.combine(datetime.today().replace(year=year, month=month, day=1), datetime.min.time())
        date_stop = datetime.combine(datetime.today().replace(year=year, month=month, day=1)+relativedelta(months=1,days=-1), datetime.max.time())
        employee_ids = [e['employee_id'][0] for e in self._context['active_ids']]
        active_ids = [*set(employee_ids)]
        search_domain = self._context['search_domain']
        if not active_ids and search_domain:
            return {
                'type': 'ir.actions.client',
                'tag': 'reload',
            }
        all_contract = self.env['hr.employee']._get_all_contracts(date_start, date_stop, states=['open', 'close'])
        for contract in all_contract.filtered(lambda c: c.employee_id.id in active_ids) if active_ids and search_domain else all_contract:
            contract._recompute_work_entries(date_start, date_stop)
        self.env.cr.execute("""
            DELETE FROM hr_work_entry WHERE date_start at time zone 'UTC' at time zone 'Asia/Ho_Chi_Minh' >= %s
            AND date_stop at time zone 'UTC' at time zone 'Asia/Ho_Chi_Minh' <= %s AND work_entry_type_id IN %s
        """, (date_start, date_stop, tuple(we_type)))
        self.env.cr.execute("""
             SELECT he.name, ha.th_att_code, ha.employee_id, he.contract_id, ha.check_in, ha.check_out
             FROM hr_employee he JOIN hr_attendance ha ON he.id = ha.employee_id
             WHERE ha.check_in at time zone 'UTC' at time zone 'Asia/Ho_Chi_Minh' >= %s
             AND ha.check_out at time zone 'UTC' at time zone 'Asia/Ho_Chi_Minh' <= %s
             AND ha.employee_id IN (SELECT id FROM hr_employee WHERE id IN %s)
             AND ha.active = true
         """, (date_start, date_stop, tuple(all_contract.mapped('employee_id').ids)))
        for attendance in self.env.cr.fetchall():
            if not attendance[4] or not attendance[5]:
                continue
            self.env['hr.work.entry'].create({
                'name': ('%s: %s' % (self._get_name_we_type(attendance[1]), attendance[0])),
                'employee_id': attendance[2],
                'work_entry_type_id': self._get_id_we_type(attendance[1]),
                'contract_id': attendance[3],
                'date_stop': attendance[5],
                'date_start': attendance[4],
            })
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }


