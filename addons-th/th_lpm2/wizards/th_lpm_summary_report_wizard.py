from odoo import models, fields

class LpmSummaryReportWizard(models.TransientModel):
    _name = 'lpm.summary.report.wizard'
    _description = 'LPM Summary Report Wizard'

    def action_print_xlsx_report(self):
        """
        Called by the button in the wizard view.
        Returns the action to download the XLSX report.
        """
        return self.env.ref('th_lpm2.action_report_lpm_summary_xlsx').report_action(self)