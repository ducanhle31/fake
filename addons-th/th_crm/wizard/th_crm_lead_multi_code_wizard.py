# -*- coding: utf-8 -*-
import re

from odoo import api, fields, models, _
from odoo.exceptions import UserError
from odoo.osv import expression


class CrmLeadMultiPhoneWizard(models.TransientModel):
    _name = "th.crm.lead.multi.code.wizard"
    _description = "Tìm danh sách cơ hội theo danh sách mã cơ hội hoặc mã khách hàng"

    th_code_select = fields.Selection(
        string="Tìm theo",
        selection=[("lead_code", "Mã cơ hội"), ("customer_code", "Mã khách hàng")],
        default="lead_code"
    )
    th_code_list = fields.Text(
        string="Danh sách mã",
        required=True,
        help="Nhập mỗi mã 1 dòng, hoặc ngăn cách bằng dấu phẩy / chấm phẩy / khoảng trắng.",
    )
    
    def _parse_code_list(self):
        self.ensure_one()

        raw = self.th_code_list or ""
        parts = re.split(r"[\n\r,; \t]+", raw)

        code_list = []
        seen = set()

        for item in parts:
            code = (item or "").strip().upper()
            if code and code not in seen:
                seen.add(code)
                code_list.append(code)

        # if len(code_list) < 2:
        #     raise UserError(_("Vui lòng nhập tối thiểu 2 mã để tìm."))

        # if len(code_list) > 100:
        #     raise UserError(_("Chỉ được tìm tối đa 100 mã trong một lần."))

        return code_list

    def th_action_search_by_list_code(self):
        self.ensure_one()
        # Lấy danh sách mã
        code_list = self._parse_code_list()

        # Lấy tên loại tìm kiếm
        code_name = {
            "lead_code": "name_id_sequence",
            "customer_code": "th_customer_code",
        }.get(self.th_code_select)

        # Kiểm tra loại tìm kiếm
        if not code_name:
            raise UserError(_("Loại tìm kiếm không hợp lệ."))

        # Lấy domain của View trước đó
        base_domain = list(self.env.context.get("domain_for_lead_multi_code", []))
        # Tạo domain lọc theo điều kiện tìm kiếm
        domain = expression.AND([
            base_domain,
            [(code_name, "in", code_list)],
        ])

        # Tìm kiếm cơ hội theo domain
        lead_ids = self.env["crm.lead"].search(domain).ids

        # Nếu không tìm thấy
        if not lead_ids:
            raise UserError(_("Không tìm thấy cơ hội nào."))

        # Đặt tên động cho View kết quả
        label = dict(self._fields["th_code_select"].selection).get(self.th_code_select, "")
        dynamic_name = _("Kết quả tìm theo danh sách %s") % label

        # Action trả về kết quả
        return {
            "type": "ir.actions.act_window",
            "name": dynamic_name,
            "display_name": dynamic_name,
            "res_model": "crm.lead",
            "view_mode": "tree,form,pivot",
            "target": "current",
            "domain": [("id", "in", lead_ids)],
            "search_view_id": self.env.ref("crm.view_crm_case_opportunities_filter").id,
            "context": {
                "hide_multi_code_button": True
            }
        }
