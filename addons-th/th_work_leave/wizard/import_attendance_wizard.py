# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
import xlrd
import base64
from datetime import datetime, timedelta
from odoo.exceptions import ValidationError


class ImportAttendanceWizard(models.TransientModel):
    _inherit = 'th.import.attendance'

    is_send_mail = fields.Boolean(string="Send mail notification", help="Send notification email after import data")

    def action_import_attendance(self):
        res = super(ImportAttendanceWizard, self).action_import_attendance()
        if not self.is_send_mail:
            return res
        self.env.ref("th_work_leave.ir_cron_th_attendence_send_mail_missing_attendance").method_direct_trigger()
        return res