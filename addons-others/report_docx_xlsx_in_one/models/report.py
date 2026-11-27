from odoo import api, fields, models
import logging
from io import BytesIO
_logger = logging.getLogger(__name__)

try:
    import xlsxwriter
except ImportError:
    _logger.debug("Can not import xlsxwriter`.")


class ReportProjectTaskXlsx(models.AbstractModel):
    _inherit = 'report.report_xlsx.abstract'

    def create_xlsx_report(self, docids, data):
        objs = self._get_objs_for_report(docids, data)
        file_data = BytesIO()

        if not hasattr(self, 'xlsx_template'):
            workbook = xlsxwriter.Workbook(file_data, self.get_workbook_options())
            self.generate_xlsx_report(workbook, data, objs)
            workbook.close()
        else:
            doc = self.generate_xlsx_report(1, data, objs)
            doc.save(file_data)

        file_data.seek(0)
        return file_data.read(), "xlsx"
