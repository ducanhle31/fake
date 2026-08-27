from dateutil.relativedelta import relativedelta

from odoo import models, _
from odoo.exceptions import ValidationError
from datetime import timedelta, datetime
from datetime import date
import pathlib
from openpyxl import load_workbook
from copy import copy
import re



class AumPayrollReport(models.AbstractModel):
    _name = 'report.th_payroll.th_aum_payroll_report'
    _description = 'Báo cáo bảng lương'
    _inherit = 'report.report_xlsx.abstract'

    def _do_query(self, options):
        query = self._get_query(options)
        self._cr.execute(query)
        result = self._cr.dictfetchall()
        return result

    def _get_query(self, options):
        payslip_ids = tuple(options.ids)
        query = f'''
                select he.registration_number, he.th_state as state_employee, he.name as name_employee, hj.name as name_job, hd.name as name_department, he.work_email, he.th_joined_date as joined1, he.th_joined_date as joined2,
                he.first_contract_date, he.th_activeness, hp.number, he.first_contract_date, tsrc.th_code, tsrc.th_insurance_paid, hc.wage, hc.th_factor, hp.th_month_days, hpl.amount_insurance, hpl1.amount_lal,
                hpl2.amount_kpi2, hpl3.amount_uni, hpwd.number_working_day, hpwd1.number_holidays, hpwd2.number_public_holidays, hpwd3.number_paid_leave from hr_payslip hp
                JOIN hr_employee he on he.id = hp.employee_id
                JOIN hr_job hj on hj.id = he.job_id
                JOIN hr_department hd on he.department_id = hd.id
                JOIN hr_contract hc on he.contract_id = hc.id
                JOIN th_salary_range_code tsrc on hc.th_code = tsrc.id
                left join ( select amount as amount_insurance, slip_id from hr_payslip_line hpl where code in ('INS')) as hpl on hp.id = hpl.slip_id
                left join ( select amount as amount_lal, slip_id from hr_payslip_line hpl where code in ('LAL')) as hpl1 on hp.id = hpl1.slip_id
                left join ( select amount as amount_kpi2, slip_id from hr_payslip_line hpl where code in ('KPI2')) as hpl2 on hp.id = hpl2.slip_id
                left join ( select amount as amount_uni, slip_id from hr_payslip_line hpl where code in ('UNI')) as hpl3 on hp.id = hpl3.slip_id
                left join ( select hpwd.payslip_id, sum(hpwd.th_num_of_days) as number_working_day from hr_payslip_worked_days hpwd where hpwd.th_code in ( 'WORK100', 'WFH') group by payslip_id) as hpwd on hp.id = hpwd.payslip_id
                left join ( select hpwd.payslip_id, sum(hpwd.th_num_of_days) as number_holidays from hr_payslip_worked_days hpwd where hpwd.th_code in ('MTL', 'WDL', 'FDL') group by payslip_id) as hpwd1 on hp.id = hpwd1.payslip_id
                left join ( select hpwd.payslip_id, sum(hpwd.th_num_of_days) as number_public_holidays from hr_payslip_worked_days hpwd where hpwd.th_code in ('PUB') group by payslip_id) as hpwd2 on hp.id = hpwd2.payslip_id
                left join ( select hpwd.payslip_id, sum(hpwd.th_num_of_days) as number_paid_leave from hr_payslip_worked_days hpwd where hpwd.th_code in ('PAL') group by payslip_id) as hpwd3 on hp.id = hpwd3.payslip_id
                where hp.id in {payslip_ids} and hp.state in ('draft','verify','done','paid')
        '''
        return query

    def name_column(self, col_index):
        string = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z']
        # if col_index <= 26:
        #     if col_index == 26:
        #         return string[0] + string[0]
        #     else:
        #         return string[col_index]
        # else:
        #     name_tt = ''
        #     name_tt2 = ''
        #     col_index1 = col_index
        #     while col_index1 > 26:
        #         if col_index1 // 26 < 26:
        #             name1 = string[col_index1 // 26 - 1]
        #             name_tt = name1 + name_tt
        #             col_index1 = col_index1 // 26
        #         else:
        #             col_index1 = col_index1 // 26
        #             name2 = string[col_index1 % 26 - 1]
        #             name_tt2 = name2 + name_tt2
        #     name3 = string[col_index % 26]
        #     name = name_tt + name_tt2 + name3 if name3 else ''
        #     return name
        if col_index < 26: return string[col_index]
        return self.name_column(col_index // 26 - 1) + string[col_index % 26]

    def copy_row(self, sheet=False, from_row=0, to_row=0, style=True, footer=False):
        """
        :param from_row: dòng cần copy
        :param to_row: dòng cần in
        :param to_row: dòng cần in
        :param style: có cần lấy style hay không
        """
        if not sheet or not int(from_row) or not int(to_row):
            return
        sheet.move_range("A{0}:DO{0}".format(from_row), rows=to_row - from_row, cols=0)
        if footer:
            for mcr in sheet.merged_cells:
                if str(from_row) in re.findall(r'\d+', str(mcr)):
                    string_row = str(mcr).replace(str(from_row), str(to_row))
                    sheet.merge_cells(string_row)
        if style:
            for cell in sheet[from_row]:
                new_cell = sheet.cell(row=to_row, column=cell.column)
                if new_cell.has_style:
                    cell._style = copy(new_cell._style)
        sheet.row_dimensions[to_row].height = sheet.row_dimensions[int(from_row)].height

    def generate_xlsx_report(self, workbook, data, objs):
        for obj in objs:
            datas = self._do_query(objs)
            obj = obj.sudo()
            template_name = 'payroll.xlsx'
            template_file = pathlib.Path(__file__).parent.parent.joinpath('static', 'excel', template_name)
            try:
                wb = load_workbook(template_file)
            except FileNotFoundError:
                raise ValidationError(_("Error: Could not find template {}").format(template_name))

            sheet = wb.worksheets[1]
            start_date = datetime.strptime(str(data['start_date']), '%Y-%m-%d').strftime('%m/%d/%Y')
            end_date = datetime.strptime(str(data['end_date']), '%Y-%m-%d').strftime('%m/%d/%Y')
            sheet.title = f"{datetime.strptime(str(data['start_date']), '%Y-%m-%d').year}.%s{datetime.strptime(str(data['start_date']), '%Y-%m-%d').month}-Payroll" %(0 if datetime.strptime(str(data['start_date']), '%Y-%m-%d').month < 10 else '')
            sheet['D2'] = str(start_date)
            sheet['D3'] = str(end_date)

            row_index = 11
            stt=1
            for i in datas:
                self.copy_row(sheet, 10, row_index)
                sheet[f'{self.name_column(0)}{row_index}'] = str(stt)
                sheet[f'{self.name_column(1)}{row_index}'] = str(i.get('registration_number'))
                sheet[f'{self.name_column(2)}{row_index}'] = str(i.get('name_employee'))
                sheet[f'{self.name_column(4)}{row_index}'] = str(i.get('name_job'))
                sheet[f'{self.name_column(5)}{row_index}'] = str()
                sheet[f'{self.name_column(6)}{row_index}'] = str(i.get('name_department'))
                sheet[f'{self.name_column(7)}{row_index}'] = str()
                sheet[f'{self.name_column(8)}{row_index}'] = str(i.get('work_email'))
                sheet[f'{self.name_column(9)}{row_index}'] = str(i.get('joined1'))
                sheet[f'{self.name_column(10)}{row_index}'] = str(i.get('joined2'))
                sheet[f'{self.name_column(11)}{row_index}'] = str(i.get('first_contract_date') - relativedelta(days=1))
                sheet[f'{self.name_column(12)}{row_index}'] = str(i.get('first_contract_date'))

                sheet[f'{self.name_column(13)}{row_index}'] = str()
                sheet[f'{self.name_column(14)}{row_index}'] = str()
                sheet[f'{self.name_column(15)}{row_index}'] = str()
                if i.get('th_activeness'):
                    if i.get('th_activeness') == 'working':
                        sheet[f'{self.name_column(16)}{row_index}'] = str('Đang làm việc')
                    if i.get('th_activeness') == 'quit':
                        sheet[f'{self.name_column(16)}{row_index}'] = str('Đã nghỉ việc')
                    if i.get('th_activeness') == 'maternity':
                        sheet[f'{self.name_column(16)}{row_index}'] = str('Nghỉ thai sản')
                    if i.get('th_activeness') == 'unpaid':
                        sheet[f'{self.name_column(16)}{row_index}'] = str('Nghỉ không lương')
                else:
                    sheet[f'{self.name_column(16)}{row_index}'] = str('')

                sheet[f'{self.name_column(17)}{row_index}'] = str(i.get('number'))
                sheet[f'{self.name_column(18)}{row_index}'] = str('')
                sheet[f'{self.name_column(19)}{row_index}'] = str(i.get('th_code'))
                sheet[f'{self.name_column(20)}{row_index}'] = str(i.get('th_insurance_paid'))

                sheet[f'{self.name_column(21)}{row_index}'] = float(i.get('th_insurance_paid') *22/100)
                sheet[f'{self.name_column(22)}{row_index}'] = float(i.get('amount_insurance'))
                sheet[f'{self.name_column(23)}{row_index}'] = float((i.get('th_insurance_paid') *22/100) + i.get('amount_insurance') + i.get('amount_uni'))
                sheet[f'{self.name_column(24)}{row_index}'] = str(i.get('wage'))
                if i.get('state_employee') == 'probationary':
                    sheet[f'{self.name_column(25)}{row_index}'] = str(start_date)
                    sheet[f'{self.name_column(26)}{row_index}'] = str(end_date)
                    sheet[f'{self.name_column(27)}{row_index}'] = f'=IF(OR(Z{row_index}="",AA{row_index}=""),0,(NETWORKDAYS(Z{row_index},AA{row_index}))+(INT(((AA{row_index}-((WEEKDAY(AA{row_index})<>7)*WEEKDAY(AA{row_index})))-Z{row_index})/7)+1)/2)'
                    sheet[f'{self.name_column(28)}{row_index}'] = str(i.get('th_factor'))
                    sheet[f'{self.name_column(29)}{row_index}'] = float(i.get('number_working_day') if i.get('number_working_day') else 0)
                    sheet[f'{self.name_column(30)}{row_index}'] = float(i.get('number_public_holidays') if i.get('number_public_holidays') else 0)
                    sheet[f'{self.name_column(31)}{row_index}'] = f'=SUM(AD{row_index}:AE{row_index})'
                    sheet[f'{self.name_column(32)}{row_index}'] = f'=IF(AC{row_index}="",0,Y{row_index}*AC{row_index}/$D$5*AF{row_index})'
                if i.get('state_employee') == 'official_staff':
                    sheet[f'{self.name_column(33)}{row_index}'] = str(start_date)
                    sheet[f'{self.name_column(34)}{row_index}'] = str(end_date)
                    sheet[f'{self.name_column(35)}{row_index}'] = f'=IF(N{row_index}="",IF(OR(AH{row_index}="",AI{row_index}=""),0,(NETWORKDAYS(AH{row_index},AI{row_index}))+(INT(((AI{row_index}-((WEEKDAY(AI{row_index})<>7)*WEEKDAY(AI{row_index})))-AH{row_index})/7)+1)/2),IF(OR(AH{row_index}="",AI{row_index}=""),0,(NETWORKDAYS(AH{row_index},AI{row_index}))+(INT(((AI{row_index}-((WEEKDAY(AI{row_index})<>7)*WEEKDAY(AI{row_index})))-AH{row_index})/7)+1)/2))'
                    sheet[f'{self.name_column(36)}{row_index}'] = float(i.get('number_working_day') if i.get('number_working_day') else 0)
                    sheet[f'{self.name_column(37)}{row_index}'] = float(i.get('number_paid_leave') if i.get('number_paid_leave') else 0)
                    sheet[f'{self.name_column(38)}{row_index}'] = float(i.get('number_holidays') if i.get('number_holidays') else 0)
                    sheet[f'{self.name_column(39)}{row_index}'] = float(i.get('number_public_holidays') if i.get('number_public_holidays') else 0)
                    sheet[f'{self.name_column(40)}{row_index}'] = f'=SUM(AK{row_index}:AN{row_index})'
                    sheet[f'{self.name_column(41)}{row_index}'] = f'=Y{row_index}/$D$5*AO{row_index}'

                sheet[f'{self.name_column(42)}{row_index}'] = str()
                sheet[f'{self.name_column(43)}{row_index}'] = float(0)
                sheet[f'{self.name_column(44)}{row_index}'] = float(i.get('amount_lal'))
                sheet[f'{self.name_column(45)}{row_index}'] = float(0)
                sheet[f'{self.name_column(46)}{row_index}'] = float(i.get('amount_kpi2'))
                sheet[f'{self.name_column(47)}{row_index}'] = float(0)
                sheet[f'{self.name_column(48)}{row_index}'] = f'=AR{row_index}+AS{row_index}+AT{row_index}+AU{row_index}+AV{row_index}'
                sheet[f'{self.name_column(49)}{row_index}'] = f'=AG{row_index}+AP{row_index}+AW{row_index}'

                sheet[f'{self.name_column(50)}{row_index}'] = str()
                sheet[f'{self.name_column(51)}{row_index}'] = str()
                sheet[f'{self.name_column(52)}{row_index}'] = str()
                sheet[f'{self.name_column(53)}{row_index}'] = str()
                sheet[f'{self.name_column(54)}{row_index}'] = f'=IF(ISERROR(MATCH($B{row_index},#REF!,0)),0,1)'
                sheet[f'{self.name_column(55)}{row_index}'] = f'=IF($BC{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(56)}{row_index}'] = f'=IF($BC{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'

                sheet[f'{self.name_column(57)}{row_index}'] = f'=IF(ISERROR(MATCH($B{row_index},#REF!,0)),0,1)'
                sheet[f'{self.name_column(58)}{row_index}'] = f'=IF($BF{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(59)}{row_index}'] = f'=IF($BF{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(60)}{row_index}'] = str()
                sheet[f'{self.name_column(61)}{row_index}'] = f'=BH{row_index}+BI{row_index}'

                sheet[f'{self.name_column(62)}{row_index}'] = f'=IF(ISERROR(MATCH($B{row_index},#REF!,0)),0,1)'
                sheet[f'{self.name_column(63)}{row_index}'] = f'=IF($BK{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(64)}{row_index}'] = f'=IF($BK{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(65)}{row_index}'] = str()
                sheet[f'{self.name_column(66)}{row_index}'] = str()
                sheet[f'{self.name_column(67)}{row_index}'] = f'=BM{row_index}+BO{row_index}'

                sheet[f'{self.name_column(68)}{row_index}'] = f'=IF(ISERROR(MATCH($B{row_index},#REF!,0)),0,1)'
                sheet[f'{self.name_column(69)}{row_index}'] = f'=IF($BQ{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(70)}{row_index}'] = f'=IF($BQ{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(71)}{row_index}'] = f'=IF($BQ{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(72)}{row_index}'] = f'=IF($BQ{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(73)}{row_index}'] = f'=IF($BQ{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(74)}{row_index}'] = f'=IF($BQ{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(75)}{row_index}'] = f'=BS{row_index}+BU{row_index}+BW{row_index}'

                sheet[f'{self.name_column(76)}{row_index}'] = f'=IF(ISERROR(MATCH($B{row_index},#REF!,0)),0,1)'
                sheet[f'{self.name_column(77)}{row_index}'] = f'=IF($BY{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(78)}{row_index}'] = f'=IF($BY{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(79)}{row_index}'] = f'=IF($BY{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(80)}{row_index}'] = f'=IF($BY{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(81)}{row_index}'] = f'=IF($BY{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(82)}{row_index}'] = f'=IF($BY{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(83)}{row_index}'] = f'=IF($BY{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(84)}{row_index}'] = f'=IF($BY{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(85)}{row_index}'] = f'=IF($BY{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(86)}{row_index}'] = f'=IF($BY{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(87)}{row_index}'] = f'=CA{row_index}+CC{row_index}+CE{row_index}+CG{row_index}+CI{row_index}'

                sheet[f'{self.name_column(88)}{row_index}'] = f'=IF(ISERROR(MATCH($B{row_index},#REF!,0)),0,1)'
                sheet[f'{self.name_column(89)}{row_index}'] = f'=IF($CK{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(90)}{row_index}'] = f'=IF($CK{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(91)}{row_index}'] = f'=IF($CK{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(92)}{row_index}'] = f'=IF($CK{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(93)}{row_index}'] = f'=IF($CK{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(94)}{row_index}'] = f'=IF($CK{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(95)}{row_index}'] = f'=IF($CK{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(96)}{row_index}'] = f'=IF($CK{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(97)}{row_index}'] = f'=IF($CK{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(98)}{row_index}'] = f'=IF($CK{row_index}=0,0,INDEX(#REF!,MATCH($B{row_index},#REF!,0)))'
                sheet[f'{self.name_column(99)}{row_index}'] = f'=CM{row_index}+CO{row_index}+CQ{row_index}+CS{row_index}+CU{row_index}'
                sheet[f'{self.name_column(100)}{row_index}'] = f'=AY{row_index}+AZ{row_index}+BA{row_index}+BB{row_index}+BE{row_index}+BJ{row_index}+BP{row_index}+BX{row_index}+CJ{row_index}+CV{row_index}'
                sheet[f'{self.name_column(101)}{row_index}'] = f'=AX{row_index}+CW{row_index}'

                sheet[f'{self.name_column(102)}{row_index}'] = float()
                sheet[f'{self.name_column(103)}{row_index}'] = float()
                sheet[f'{self.name_column(104)}{row_index}'] = float()
                sheet[f'{self.name_column(105)}{row_index}'] = float()
                sheet[f'{self.name_column(106)}{row_index}'] = float()
                sheet[f'{self.name_column(107)}{row_index}'] = float()
                sheet[f'{self.name_column(108)}{row_index}'] = f'=CY{row_index}+CZ{row_index}+DA{row_index}+DB{row_index}+DD{row_index}'
                sheet[f'{self.name_column(109)}{row_index}'] = float()
                sheet[f'{self.name_column(110)}{row_index}'] = float()
                sheet[f'{self.name_column(111)}{row_index}'] = float()
                sheet[f'{self.name_column(112)}{row_index}'] = float()
                sheet[f'{self.name_column(113)}{row_index}'] = float()
                sheet[f'{self.name_column(114)}{row_index}'] = float()
                sheet[f'{self.name_column(115)}{row_index}'] = float()
                sheet[f'{self.name_column(116)}{row_index}'] = float()
                sheet[f'{self.name_column(117)}{row_index}'] = float()
                sheet[f'{self.name_column(118)}{row_index}'] = str()
                row_index +=1
                stt +=1

            return wb

    def xlsx_template(self):
            return True