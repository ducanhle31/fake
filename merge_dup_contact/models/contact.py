from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ResPartner(models.Model):
    _inherit = 'res.partner'

    group_id = fields.Many2one('res.partner.group', string='Group')


    def th_rollback_partner(self, condition, query_list):
        for rec in self:
            query1 = """UPDATE res_partner SET active = true WHERE id IN %s"""
            query2 = """UPDATE account_move am SET partner_id = dam.partner_id FROM d15_account_move dam 
                        WHERE dam.partner_id IN %s
                        AND am.id = dam.id 
                        AND am.partner_id != dam.partner_id;"""
            query3 = """UPDATE account_move am 
                        SET th_introducer_id = dam.th_introducer_id 
                        FROM d15_account_move dam 
                        WHERE dam.th_introducer_id IN %s
                        AND am.id = dam.id 
                        AND am.th_introducer_id != dam.th_introducer_id;"""
            query4 = """UPDATE account_payment ap
                        SET partner_id = dap.partner_id 
                        FROM d15_account_payment dap
                        WHERE dap.partner_id IN %s
                        AND ap.id = dap.id 
                        AND ap.partner_id != dap.partner_id;"""
            query5 = """UPDATE ccs_lead cl
                        SET th_partner_id = dcl.th_partner_id 
                        FROM d15_ccs_lead dcl
                        WHERE dcl.th_partner_id IN %s
                        AND cl.id = dcl.id 
                        AND cl.th_partner_id != dcl.th_partner_id;"""
            query6 = """UPDATE crm_lead cl
                        SET partner_id = dcl.partner_id 
                        FROM d15_crm_lead dcl
                        WHERE dcl.partner_id IN %s
                        AND cl.id = dcl.id 
                        AND cl.partner_id != dcl.partner_id;"""
            query7 = """UPDATE crm_lead cl
                        SET th_partner_referred_id = dcl.th_partner_referred_id 
                        FROM d15_crm_lead dcl
                        WHERE dcl.th_partner_referred_id IN %s
                        AND cl.id = dcl.id 
                        AND cl.th_partner_referred_id != dcl.th_partner_referred_id;"""
            query8 = """UPDATE pom_lead pl
                        SET th_partner_id = dpl.th_partner_id 
                        FROM d15_pom_lead dpl
                        WHERE dpl.th_partner_id IN %s
                        AND pl.id = dpl.id 
                        AND pl.th_partner_id != dpl.th_partner_id;"""
            query9 = """UPDATE pom_lead pl
                        SET th_partner_reference_id = dpl.th_partner_reference_id 
                        FROM d15_pom_lead dpl
                        WHERE dpl.th_partner_reference_id IN %s
                        AND pl.id = dpl.id 
                        AND pl.th_partner_reference_id != dpl.th_partner_reference_id;"""
            query10 = """UPDATE prm_lead pl
                        SET th_partner_id = dpl.th_partner_id 
                        FROM d15_prm_lead dpl
                        WHERE dpl.th_partner_id IN %s
                        AND pl.id = dpl.id 
                        AND pl.th_partner_id != dpl.th_partner_id;"""
            query11 = """UPDATE prm_lead pl
                        SET th_partner_reference_id = dpl.th_partner_reference_id 
                        FROM d15_prm_lead dpl
                        WHERE dpl.th_partner_reference_id IN %s
                        AND pl.id = dpl.id 
                        AND pl.th_partner_reference_id != dpl.th_partner_reference_id;"""
            query12 = """UPDATE res_partner_bank rpb
                        SET partner_id = drpb.partner_id 
                        FROM d15_res_partner_bank drpb
                        WHERE drpb.partner_id IN %s
                        AND rpb.id = drpb.id 
                        AND rpb.partner_id != drpb.partner_id;"""
            query13 = """UPDATE sale_order so
                        SET partner_id = dso.partner_id 
                        FROM d15_sale_order dso
                        WHERE dso.partner_id IN %s
                        AND so.id = dso.id 
                        AND so.partner_id != dso.partner_id;"""
            query14 = """UPDATE sale_order_line sol
                        SET order_partner_id = dsol.order_partner_id 
                        FROM d15_sale_order_line dsol
                        WHERE dsol.order_partner_id IN %s
                        AND sol.id = dsol.id 
                        AND sol.order_partner_id != dsol.order_partner_id;"""
            query15 = """UPDATE th_apm ta
                        SET th_partner_id = dta.th_partner_id 
                        FROM d15_th_apm dta
                        WHERE dta.th_partner_id IN %s
                        AND ta.id = dta.id 
                        AND ta.th_partner_id != dta.th_partner_id;"""
            query16 = """UPDATE th_apm ta
                        SET th_partner_reference_id = dta.th_partner_reference_id 
                        FROM d15_th_apm dta
                        WHERE dta.th_partner_reference_id IN %s
                        AND ta.id = dta.id 
                        AND ta.th_partner_reference_id != dta.th_partner_reference_id;"""
            query17 = """UPDATE th_apm_contact_trait tact
                        SET th_partner_id = dtact.th_partner_id 
                        FROM d15_th_apm_contact_trait dtact
                        WHERE dtact.th_partner_id IN %s
                        AND tact.id = dtact.id 
                        AND tact.th_partner_id != dtact.th_partner_id;"""
            query18 = """UPDATE th_apm_lead_trait talt
                        SET th_partner_id = dtalt.th_partner_id 
                        FROM d15_th_apm_lead_trait dtalt
                        WHERE dtalt.th_partner_id IN %s
                        AND talt.id = dtalt.id 
                        AND talt.th_partner_id != dtalt.th_partner_id;"""
            query19 = """UPDATE th_lecturer_profile tlp
                        SET th_partner_id = dtlp.th_partner_id 
                        FROM d15_th_lecturer_profile dtlp
                        WHERE dtlp.th_partner_id IN %s
                        AND tlp.id = dtlp.id 
                        AND tlp.th_partner_id != dtlp.th_partner_id;"""
            query20 = """UPDATE th_student ts
                        SET th_partner_id = dts.th_partner_id 
                        FROM d15_th_student dts
                        WHERE dts.th_partner_id IN %s
                        AND ts.id = dts.id 
                        AND ts.th_partner_id != dts.th_partner_id;"""
            query21 = """UPDATE th_student_profile tsp
                        SET th_partner_id = dtsp.th_partner_id 
                        FROM d15_th_student_profile dtsp
                        WHERE dtsp.th_partner_id IN %s
                        AND tsp.id = dtsp.id 
                        AND tsp.th_partner_id != dtsp.th_partner_id;"""
            query22 = """UPDATE th_trm_lead ttl
                        SET th_partner_reference_id = dttl.th_partner_reference_id 
                        FROM d15_th_trm_lead dttl
                        WHERE dttl.th_partner_reference_id IN %s
                        AND ttl.id = dttl.id 
                        AND ttl.th_partner_reference_id != dttl.th_partner_reference_id;"""
            if 1 in query_list:
                self.env.cr.execute(query1, (condition,))
            if 2 in query_list:
                self.env.cr.execute(query2, (condition,))
            if 3 in query_list:
                self.env.cr.execute(query3, (condition,))
            if 4 in query_list:
                self.env.cr.execute(query4, (condition,))
            if 5 in query_list:
                self.env.cr.execute(query5, (condition,))
            if 6 in query_list:
                self.env.cr.execute(query6, (condition,))
            if 7 in query_list:
                self.env.cr.execute(query7, (condition,))
            if 8 in query_list:
                self.env.cr.execute(query8, (condition,))
            if 9 in query_list:
                self.env.cr.execute(query9, (condition,))
            if 10 in query_list:
                self.env.cr.execute(query10, (condition,))
            if 11 in query_list:
                self.env.cr.execute(query11, (condition,))
            if 12 in query_list:
                self.env.cr.execute(query12, (condition,))
            if 13 in query_list:
                self.env.cr.execute(query13, (condition,))
            if 14 in query_list:
                self.env.cr.execute(query14, (condition,))
            if 15 in query_list:
                self.env.cr.execute(query15, (condition,))
            if 16 in query_list:
                self.env.cr.execute(query16, (condition,))
            if 17 in query_list:
                self.env.cr.execute(query17, (condition,))
            if 18 in query_list:
                self.env.cr.execute(query18, (condition,))
            if 19 in query_list:
                self.env.cr.execute(query19, (condition,))
            if 20 in query_list:
                self.env.cr.execute(query20, (condition,))
            if 21 in query_list:
                self.env.cr.execute(query21, (condition,))
            if 22 in query_list:
                self.env.cr.execute(query22, (condition,))

class ResPartnerGroup(models.Model):
    _name = 'res.partner.group'
    _description = ''
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char()
    main_partner_id = fields.Many2one('res.partner', string='Main Partner', tracking=True)
    merge_partner_ids = fields.One2many('res.partner', 'group_id', tracking=True)
    rule_id = fields.Many2one('res.partner.rule', string='Rule')
    state = fields.Selection([('draft', 'Draft'), ('confirm', 'Confirmed'), ('done', 'Merged')], default='draft', required=1)
    th_is_difference = fields.Boolean("Đánh dấu")

    def find_duplicate(self):
        for rec in self:
            domain = [('id','!=',rec.main_partner_id.id)]
            if rec.rule_id:
                if rec.rule_id.th_is_crm_srm:
                    selected_module = rec.rule_id.module
                    modules_to_find = ['CRM','SRM',selected_module]
                    for module in modules_to_find:
                        domain.append(('th_module_ids.name','=',module))

                if rec.rule_id.th_is_one_module:
                    selected_module = rec.rule_id.module
                    domain.append(('th_module_ids.name','=', selected_module))

            sub_partners = self.env['res.partner'].sudo().search(domain + [
                '|', '|','|',
                ('phone', '=', rec.name),
                ('email', '=', rec.name),
                ('th_customer_code', '=', rec.name),
                ('th_affiliate_code','=',rec.name)
            ])
            rec.write({'state': 'confirm', 'merge_partner_ids': [(6, 0, sub_partners.ids)]})



    def action_delete_aff_code(self):
        active_ids = self.env['res.partner.group'].browse(self._context.get('active_ids'))
        contact = []
        for i in range(0, len(active_ids), 10):
            contact.append(active_ids[i:i + 10])
        for data in contact:
            self.sudo().with_delay().th_delete_aff_code(data)

    def th_delete_aff_code(self, data):
        for rec in data:
            if rec.rule_id.module == "PRM" and rec.merge_partner_ids:
                for res in rec.merge_partner_ids:
                    res.th_affiliate_code = False

    def th_action_mark_customer_code(self):
        active_ids = self.env['res.partner.group'].browse(self._context.get('active_ids'))
        contact = []
        for i in range(0, len(active_ids), 10):
            contact.append(active_ids[i:i + 10])
        for data in contact:
            self.sudo().with_delay().th_mark_code(data)

    def th_mark_code(self, data):
        for rec in data:
            if rec.merge_partner_ids and rec.main_partner_id:
                for record in rec.merge_partner_ids:
                    if record.th_customer_code != rec.main_partner_id.th_customer_code:
                        rec.th_is_difference = True

    def merge_contact(self):
        for rec in self:
            ResPartner = self.env['res.partner']
            ResPartner.with_delay()._merge_method(rec.main_partner_id, rec.merge_partner_ids)
            rec.write({'state': 'done'})

    def action_find_duplicate(self):
        chunk_list = [self[i:i + 100] for i in range(0, len(self), 100)]
        for chunk in chunk_list:
            chunk.with_delay().find_duplicate()

    def action_merge_contact(self):
        chunk_list = [self[i:i + 100] for i in range(0, len(self), 100)]
        for chunk in chunk_list:
            chunk.with_delay().merge_contact()

    def action_open_merge_partner(self):
        self.ensure_one()
        return {
            'name': 'Merge Partner',
            'view_mode': 'tree,form',
            'res_model': 'res.partner',
            'type': 'ir.actions.act_window',
            'domain': [('id', 'in', self.merge_partner_ids.ids)],
            'target': 'current',
        }

class ResPartnerRule(models.Model):
    _name = 'res.partner.rule'
    _description = ''
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(required=True, tracking=True)
    module = fields.Selection([('PRM', 'PRM'),
                               ('SRM', 'SRM'),
                               ('APM', 'APM'),
                               ('CRM', 'CRM'),
                               ('TRM', 'TRM')], default='PRM', required=1, tracking=True)
    group_ids = fields.One2many('res.partner.group', 'rule_id')
    group_count = fields.Integer(compute='_compute_group_count')
    state = fields.Selection([('draft', 'Draft'), ('done', 'Done')], default='draft')

    th_is_one_module = fields.Boolean("Check 1 module", default=True, help="Tắt để hiện đầy đủ")
    th_is_crm_srm = fields.Boolean("Check CRM/SRM", default = False)

    @api.onchange('th_is_one_module','th_is_crm_srm')
    def th_check_boolean_true(self):
        for rec in self:
            if rec.th_is_crm_srm:
                rec.th_is_one_module = False
            else:
                rec.th_is_crm_srm = False


    def _compute_group_count(self):
        for rule in self:
            rule.group_count = len(rule.group_ids)

    def action_open_contact_group_list(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Contact Groups',
            'res_model': 'res.partner.group',
            'view_mode': 'tree,form',
            'domain': [('rule_id', '=', self.id)],
            'context': {'create': False},
        }

    def create_partner_group_list_phone(self):
        self.create_partner_group_list('phone', self.module)

    def create_partner_group_list_email(self):
        self.create_partner_group_list('email', self.module)

    def create_partner_group_list_aff_code(self):
        self.create_partner_group_list('th_affiliate_code', self.module)

    def create_partner_group_list_ccode(self):
        self.create_partner_group_list('th_customer_code', self.module)

    def create_partner_group_list(self, by_type, module):
        self.env.cr.execute("""
            SELECT DISTINCT rp.id, rp.{by_type} 
            FROM res_partner rp
            INNER JOIN res_partner_therp_module_rel rpm ON rp.id = rpm.res_partner_id
            INNER JOIN therp_module tm ON rpm.therp_module_id = tm.id
            INNER JOIN (
                SELECT {by_type}
                FROM res_partner
                WHERE {by_type} IS NOT NULL AND {by_type} != '' AND active = true
                GROUP BY {by_type}
                HAVING COUNT(*) > 1
            ) duplicate_emails ON rp.{by_type} = duplicate_emails.{by_type}
            WHERE LOWER(tm.name) = LOWER(%s)
            AND rp.{by_type} IS NOT NULL AND rp.{by_type} != ''
            AND rp.active = true
            ORDER BY rp.id;
        """.format(by_type=by_type), (module,))
        results = self.env.cr.fetchall()
        chunk_list = [results[i:i + 100] for i in range(0, len(results), 100)]
        for res in chunk_list:
            for r in res:
                self.env['res.partner.group'].with_delay().create({
                    'name': r[1],
                    'main_partner_id': r[0],
                    'state': 'draft',
                    'rule_id': self.id
                })
        self.write({'state': 'done'})









