# -*- coding: utf-8 -*-
from odoo import models


class MailActivity(models.Model):
    _inherit = 'mail.activity'

    def activity_format(self):
        # Kế thừa định dạng hoạt động để bổ sung thông tin phê duyệt tùy chỉnh
        result = super(MailActivity, self).activity_format()
        activity_type_approval_id = self.env.ref('th_custom_approvals.mail_activity_data_approval').id
        for activity in result:
            if activity['activity_type_id'][0] == activity_type_approval_id and \
                    activity['res_model'] == 'th.custom.approval.request':
                request = self.env['th.custom.approval.request'].browse(activity['res_id'])
                approver = request.th_approver_ids.filtered(lambda approver: activity['user_id'][0] == approver.th_user_id.id)
                activity['approver_id'] = approver.id
                activity['approver_status'] = approver.th_status
        return result
