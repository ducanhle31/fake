from odoo import models


class AdmissionDecision(models.Model):
    _inherit = "th.admission.decision"

    def _process_th_action_confirm(self):
        res = super()._process_th_action_confirm()
        for rec in self:
            leads = self.env['crm.lead'].sudo().search([
                ('th_decision_id', '=', rec.id),
                ('th_admission_decision', '=', True)
            ])
            profile_context = {
                'update_import': True,
                'tracking_disable': True,
                'crm_create': True,
                'mail_create_nosubscribe': True,
                'mail_post_autofollow': False,
            }
            # Sử dụng set để đảm bảo mỗi hồ sơ chỉ update đúng 1 lần duy nhất, chống trùng bản ghi
            updated_profile_ids = set()
            for lead in leads:
                profile = lead.th_student_profile_id
                if profile and profile.id not in updated_profile_ids:
                    updated_profile_ids.add(profile.id)
                    profile.sudo().with_context(**profile_context).write({
                        'th_decision_name': rec.name,
                        'th_decision_date': rec.th_decision_date,
                        'th_student_code': lead.th_student_code or False,
                    })
        return res

    def th_draft(self):
        for rec in self:
            leads = self.env['crm.lead'].sudo().search([('th_decision_id', '=', rec.id)])
            profile_context = {
                'update_import': True,
                'tracking_disable': True,
                'crm_create': True,
            }
            # Gom toàn bộ hồ sơ update 1 lần duy nhất bằng batch update của Odoo
            profiles = leads.mapped('th_student_profile_id')
            if profiles:
                profiles.sudo().with_context(**profile_context).write({
                    'th_decision_name': False,
                    'th_decision_date': False,
                    'th_student_code': False,
                })
        return super().th_draft()
