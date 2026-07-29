# -*- coding: utf-8 -*-
import logging

_logger = logging.getLogger(__name__)


def post_init_hook(cr, registry):
    """
    Hook được gọi sau khi cài đặt hoặc cập nhật module
    Reset quyền manager của các module HR về false cho TẤT CẢ user trong hệ thống
    """
    from odoo import api, SUPERUSER_ID
    
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    manager_groups_to_remove = [
        # HR Payroll - Tất cả quyền
        'hr_payroll.group_hr_payroll_employee_manager', 
        'hr_payroll.group_hr_payroll_user', 
        'hr_payroll.group_hr_payroll_manager',
        
        # HR - Tất cả quyền      
        'hr.group_hr_manager',
        'hr.group_hr_user',
        
        # HR Contract - Tất cả quyền
        'hr_contract.group_hr_contract_manager',
        'hr_contract.group_hr_contract_user',
        
        # HR Attendance - Tất cả quyền
        'hr_attendance.group_hr_attendance_user',
        'hr_attendance.group_hr_attendance_manager',
        'hr_attendance.group_hr_attendance_officer',
        
        # HR Holidays/Time Off - Tất cả quyền
        'hr_holidays.group_hr_holidays_manager',
        'hr_holidays.group_hr_holidays_user',
        'hr_holidays.group_hr_holidays_responsible',
        
        # HR Expense - Tất cả quyền
        'hr_expense.group_hr_expense_manager',
        'hr_expense.group_hr_expense_user',
        'hr_expense.group_hr_expense_team_approver',
        
        # HR Recruitment - Tất cả quyền
        'hr_recruitment.group_hr_recruitment_manager',
        'hr_recruitment.group_hr_recruitment_user',
        'hr_recruitment.group_hr_recruitment_interviewer',
        
        # HR Fleet - Tất cả quyền
        'fleet.fleet_group_manager',
        'fleet.fleet_group_user',
        
        # HR Appraisal - Tất cả quyền (nếu có)
        'hr_appraisal.group_hr_appraisal_manager',
        'hr_appraisal.group_hr_appraisal_user',
        
        # HR Referral - Tất cả quyền (nếu có)
        'hr_referral.group_hr_referral_user',
        
        # HR Skills - Tất cả quyền (nếu có)
        'hr_skills.group_hr_skills_manager',
        
        # HR Org Chart - Tất cả quyền (nếu có)
        'hr_org_chart.group_hr_orgchart_user',
    ]
    
    try:
        # Lấy tất cả các group cần xóa
        groups_to_remove = []
        for group_xml in manager_groups_to_remove:
            try:
                group = env.ref(group_xml, raise_if_not_found=False)
                if group:
                    groups_to_remove.append(group)
                    _logger.info(f"Sẽ xóa quyền: {group.name} ({group_xml})")
                else:
                    _logger.warning(f"Không tìm thấy group: {group_xml}")
            except Exception as e:
                _logger.error(f"Lỗi khi tìm group {group_xml}: {str(e)}")
                continue
        
        if not groups_to_remove:
            _logger.warning("Không có group nào để xóa")
            return
        
        # Lấy tất cả user trong hệ thống 
        all_users = env['res.users'].search([
            ('id', '!=', SUPERUSER_ID), 
            ('active', '=', True),
        ])
        
        _logger.info(f"Tìm thấy {len(all_users)} user cần xử lý")
        
        # Reset quyền cho từng user
        users_updated = 0
        total_groups_removed = 0
        
        for user in all_users:
            try:
                # Lấy danh sách quyền hiện tại của user
                current_groups = user.groups_id
                
                # Tìm các quyền cần xóa mà user đang có
                groups_to_remove_from_user = []
                for group in groups_to_remove:
                    if group in current_groups:
                        groups_to_remove_from_user.append(group)
                
                # Nếu user có quyền cần xóa, thực hiện xóa
                if groups_to_remove_from_user:
                    groups_commands = [(3, group.id) for group in groups_to_remove_from_user]
                    user.write({'groups_id': groups_commands})
                    
                    users_updated += 1
                    total_groups_removed += len(groups_to_remove_from_user)
                    
                    _logger.info(f"User '{user.login}' (ID: {user.id}): Đã xóa {len(groups_to_remove_from_user)} quyền")
                    for group in groups_to_remove_from_user:
                        _logger.info(f"  - {group.name}")
            
            except Exception as e:
                _logger.error(f"Lỗi khi xử lý user {user.login}: {str(e)}")
                continue
            
        # Cập nhật default_user để user mới không có các quyền này
        default_user = env.ref('base.default_user', raise_if_not_found=False)
        if default_user:
            groups_commands = [(3, group.id) for group in groups_to_remove if group in default_user.groups_id]
            if groups_commands:
                default_user.write({
                    'active': False,
                    'groups_id': groups_commands
                })
                _logger.info("Đã cập nhật base.default_user để user mới không nhận các quyền manager")
    
    except Exception as e:
        _logger.error(f"Lỗi khi reset quyền: {str(e)}", exc_info=True)
    
    _logger.info("Hoàn tất cấu hình quyền mặc định cho module Payroll và các module HR liên quan")

    try:
        codes_to_disable = ['Basic Salary', 'Gross', 'Attachment of Salary', 'Assignment of Salary',
                            'Child Support', 'Deduction', 'Reimbursement', 'Net Salary']
        rules = env['hr.salary.rule'].search([('name', 'in', codes_to_disable)])
        rules.write({'active': False})
    except Exception as e:
        _logger.info("Lỗi khi vô hiệu hóa các salary rule mặc định: %s", str(e))