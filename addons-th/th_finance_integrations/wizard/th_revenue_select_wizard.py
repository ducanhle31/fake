from odoo import models, fields, api

class RevenueSelectionWizard(models.TransientModel):
    _name = 'th.revenue.selection.wizard'
    _description = 'Wizard chọn dữ liệu phân bổ'

    # lựa chọn từ danh sách cơ hội CRM
    def action_select_list_crm_lead(self):
        allocation_id = self._context.get('default_allocation_id')
        all_lead = self.env['th.account.move.line'].search([('th_revenue_allocation_id', '=', False), ('th_credit', '!=', 0)]).mapped(
            'th_crm_lead_id').ids
        action = self.env['ir.actions.act_window']._for_xml_id('th_finance_integrations.crm_lead_action_phanbo')
        view_id = self.env.ref('th_finance_integrations.th_crm_tree_view_oppor_phanbo').id
        lead_lists = self.env['crm.lead'].search(
            [('id', 'in', all_lead)])
        action['domain'] = [('id', 'in', lead_lists.ids)]
        action['context'] = {'create': 0, 'delete': 0, 'select_revenue_list': allocation_id}
        action['target'] = 'new'
        action['view_id'] = view_id
        return action

    # lựa chọn từ danh sách bút toán ghi có
    def action_select_list_account_move_line(self):
        allocation_id = self._context.get('default_allocation_id')
        all_lead = self.env['th.account.move.line'].search(
            [('th_revenue_allocation_id', '=', False), ('th_credit', '!=', 0)]).ids
        action = self.env['ir.actions.act_window']._for_xml_id('th_select_module.action_th_account_move_line')
        view_id = self.env.ref('th_select_module.view_th_account_move_line_tree').id
        action['domain'] = [('id', 'in', all_lead)]
        action['context'] = {'create': 0, 'delete': 0, 'select_account_move_line': allocation_id}
        action['target'] = 'new'
        action['view_id'] = view_id
        return action