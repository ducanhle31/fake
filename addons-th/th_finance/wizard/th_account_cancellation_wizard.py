# -*- coding: utf-8 -*-

from odoo import _, fields, models, api, exceptions


class ThAccountCancellation(models.TransientModel):
    _name = 'th.account.cancellation'
    _description = 'Huỷ tài khoản kế toán'

    def action_account_archive(self):
        active_ids = self.env.context.get('active_ids', [])
        active_model = self.env.context.get('active_model', False)
        if not active_model or not active_ids:
            return
        model = self.env[active_model]
        records = model.browse(active_ids)
        check_journal = self.env['account.journal'].search([('default_account_id', '=', records.ids)])
        check_account_move_line = self.env['account.move.line'].search([('account_id', '=', records.ids)])
        if check_journal:
            raise exceptions.UserError(
                'Tài khoản đã được cấu hình trong một sổ nhật ký. Vui lòng xoá tài khoản trong cấu hình sổ!')
        elif check_account_move_line:
            if sum(check_account_move_line.mapped('debit')) != sum(check_account_move_line.mapped('credit')):
                raise exceptions.UserError(
                    'Tài khoản đang có số dư. Vui lòng thực hiện điều chuyển đến khi hết số dư trước khi thực hiện huỷ tài khoản!')
        records.write({'active': False})
