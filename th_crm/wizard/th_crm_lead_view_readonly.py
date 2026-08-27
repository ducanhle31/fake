from odoo import models, fields, api

class CRMLeadViewReadonlyWizard(models.TransientModel):
    _name = 'th.crm.lead.view.readonly.wizard'
    _description = 'Readonly CRM Lead View Wizard'
    _inherit = ['mail.thread', 'mail.activity.mixin']