from typing import Annotated

from odoo.exceptions import UserError
from fastapi import APIRouter, Depends, HTTPException, Path
from ..dependencies import authenticated_fastapi_endpoint
from odoo.addons.fastapi.models.fastapi_endpoint import FastapiEndpoint as ThFastapi
import time
from odoo.fields import Datetime, Date

router = APIRouter(tags=["CRM"])

def _write_log(self, *, duration_ms: float, function_name: str, state: str, request_data: dict = None, message: str = None):
    # mask data nhạy cảm
    def th_sanitize_for_log(data: dict) -> dict:
        if not data:
            return {}
        safe = data.copy()
        for key in ('th_phone', 'th_email'):
            if key in safe:
                safe[key] = '******'
        return safe

    self.env['th.log.api'].sudo().create({
        'th_model': self._name,
        'th_function_call': function_name,
        'state': state,
        'th_description': message,
        'th_input_data': th_sanitize_for_log(request_data),
        'is_log_fast_api': True,
        'th_time_response': duration_ms,
    })


@router.post("/api/crmleads")
def create_crm_lead(
    lead_data: dict,
    fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)]
):
    start = time.perf_counter()
    try:
        if not fastapi:
            raise HTTPException(status_code=401, detail="Không có quyền truy cập")

        # Khởi tạo các giá trị mặc định
        th_origin = False
        th_source_group_id = False
        th_partner_referred_id = False
        th_channel_id = fastapi.env['th.info.channel'].search([('uuid', '=', lead_data.get('th_channel_id'))], limit=1).id if lead_data.get('th_channel_id') else fastapi.env.ref('th_setup_parameters.th_channel_unknown').id
        th_ownership = fastapi.env['th.ownership.unit'].search(
            [('th_code', '=', lead_data.get('context').get('th_ownership_code'))], limit=1)
        check_module = fastapi.env['ir.config_parameter'].sudo().get_param('th_check_partner_module')

        # Xử lý ngành học
        th_major_id = False
        # if lead_data.get('th_major_code_university'):
        #     major = fastapi.env['th.university.major'].search([
        #         ('th_major_code_university', '=', lead_data.get('th_major_code_university'))
        #     ], limit=1)
        #     if major:
        #         th_major_id = major.th_major_id

        # Xử lý trường và nghành
        if lead_data.get('th_warehouse_code'):
            th_origin = fastapi.env['th.origin'].search([
                ('th_code', '=', lead_data.get('th_warehouse_code'))
            ])
            if th_origin and lead_data.get('th_major_code_university'):
                for rec in th_origin:
                    for major in rec.th_university_major_ids:
                        if major.th_major_code_university == lead_data.get('th_major_code_university'):
                            th_major_id = major.th_major_id

        # Xử lý nguồn
        if lead_data.get('th_utm_source'):
            th_source_group = fastapi.env['th.source.group'].search([
                ('name', '=', lead_data.get('th_utm_source'))
            ], limit=1)
            if th_source_group:
                th_source_group_id = th_source_group.id
            else:
                th_source_group_id = fastapi.env['th.source.group'].create({
                    'name': lead_data.get('th_utm_source')
                }).id

        # Xử lý người giới thiệu
        if lead_data.get('th_affiliate_code'):
            th_partner_referred_id = fastapi.env['res.partner'].search([
                ('th_affiliate_code', '=', lead_data.get('th_affiliate_code'))
            ], limit=1)

        # Tìm kiếm partner
        domain = []
        if lead_data.get('th_phone'):
            domain = ['|', ('phone', '=', lead_data.get('th_phone')), ('th_phone2', '=', lead_data.get('th_phone'))]
        if lead_data.get('th_email'):
            domain = ['|',] + domain + [('email', '=', lead_data.get('th_email'))] if domain else [('email', '=', lead_data.get('th_email'))]
        if check_module:
            domain.append(('th_module_ids', 'in', fastapi.env.ref('th_setup_parameters.th_crm_module').ids))

        partner = False
        if domain:
            partner = fastapi.env['res.partner'].search(domain, limit=1)
            if partner:
                # Cập nhật thông tin phone cho partner nếu cần
                if partner.phone and not partner.th_phone2 and lead_data.get('th_phone') and partner.phone != lead_data.get('th_phone'):
                    partner.write({'th_phone2': lead_data.get('th_phone')})
                elif not partner.phone and lead_data.get('th_phone'):
                    partner.write({'phone': lead_data.get('th_phone')})
                elif partner.th_phone2 and partner.phone and lead_data.get('th_phone') and lead_data.get('th_phone') not in [partner.th_phone2, partner.phone]:
                    partner.write({
                        'comment': partner.comment + '\nSố điện thoại mới: ' + lead_data.get('th_phone') if partner.comment 
                        else 'Số điện thoại mới: ' + lead_data.get('th_phone')
                    })

        # Tạo partner mới nếu chưa tồn tại
        if not partner:
            partner = fastapi.env['res.partner'].create({
                'name': lead_data.get('th_customer') or lead_data.get('th_phone'),
                'phone': lead_data.get('th_phone'),
                'email': lead_data.get('th_email'),
                'th_check_module': True,
            })

        # Tạo cơ hội mới
        new_opportunity = {
            'partner_id': partner.id,
            'th_origin_id': th_origin.id if th_origin else fastapi.env.ref('th_setup_parameters.th_aum_university_origin').id,
            'th_major_id': th_major_id.id if th_major_id else False,
            'th_last_check': Datetime.now(),
            'th_partner_referred_id': th_partner_referred_id.id if th_partner_referred_id else False,
            'th_lead_aff_id': lead_data.get('id'),
            'th_ownership_id': th_ownership.id if th_ownership else False,
            'th_description': lead_data.get('th_description'),
            'th_source_name': lead_data.get('th_source_name'),
            'th_utm_source': lead_data.get('th_utm_source'),
            'th_utm_medium': lead_data.get('th_utm_medium'),
            'th_utm_campaign': lead_data.get('th_utm_campaign'),
            'th_utm_term': lead_data.get('th_utm_term'),
            'th_utm_content': lead_data.get('th_utm_content'),
            'th_source_group_id': th_source_group_id,
            'th_channel_id': th_channel_id,
            'th_form_name': lead_data.get('th_form_name'),
            'th_uuid_form': lead_data.get('th_uuid_form'),
            'th_graduation_system_id': fastapi.env['th.graduation.system'].search([('uuid', '=', lead_data.get('th_graduation_system_id'))], limit=1).id if lead_data.get('th_graduation_system_id') else False,
        }

        # Xử lý form configuration
        if lead_data.get('context').get('th_form_id') and lead_data.get('context').get('aff_crm_lead_form'):
            th_formio_pro = fastapi.env['th.formio.builder.field.aff.default'].search([
                ('th_uuid', '=', lead_data.get('context').get('th_form_id'))
            ], limit=1)
            if th_formio_pro:
                if th_formio_pro.th_is_multi_field:
                    th_origin_multi = fastapi.env['th.formio.builder.field.aff.default.line'].search([
                                    ('th_formio_default_id', '=', th_formio_pro.id),
                                    ('th_origin_id.th_code', '=', lead_data.get('th_warehouse_code')),
                                    ], limit=1)
                    th_dividing_ring_id = th_origin_multi.th_dividing_ring_id.id if th_origin_multi else False
                else:
                    th_dividing_ring_id = th_formio_pro.th_dividing_ring_id.id if th_formio_pro.th_dividing_ring_id else False
                new_opportunity.update({
                    'th_dividing_ring_id': th_dividing_ring_id,
                    'th_status_group_id': th_formio_pro.th_status_group_id.id if th_formio_pro.th_status_group_id else False,
                    'th_status_detail_id': th_formio_pro.th_status_detail_id.id if th_formio_pro.th_status_detail_id else False,
                })
                

        # Tạo CRM Lead
        crm_lead = fastapi.env['crm.lead'].sudo().create(new_opportunity)

        # Kiểm tra trùng lặp
        result = {
            'crm_id': crm_lead.id,
            'duplicate': False
        }

        if lead_data.get('id') and crm_lead:
            exist_lead = fastapi.env['crm.lead'].sudo().search([
                ('id', '!=', crm_lead.id),
                ('th_origin_id', '=', crm_lead.th_origin_id.id),
                ('partner_id', '=', crm_lead.partner_id.id),
                ('th_is_a_duplicate_opportunity', '=', False)
            ], limit=1)

            if exist_lead:
                result['duplicate'] = True
                th_last_check = (Date.today() - exist_lead.th_last_check.date()).days
                check_condition = fastapi.env['th.check.condition'].search([
                    ('th_date_from', '<=', th_last_check),
                    ('th_date_to', '>', th_last_check),
                    ('th_crm_level_id', '=', exist_lead.stage_id.id),
                    ('th_status_detail_id', '=', exist_lead.th_status_detail_id.id)
                ], limit=1)

                if check_condition:
                    result['th_dup_state'] = 'processed'
                    result['th_selection_dup_result'] = 'keep' if check_condition.th_result == 'keep' else 'change'
                else:
                    result['th_dup_state'] = 'processing'
        result['th_processing_time'] = round(time.perf_counter() - start, 4) * 1000
        _write_log(
            fastapi,
            state='success',
            duration_ms=result['th_processing_time'],
            function_name='create_crm_lead',
            request_data=lead_data,
            message='Tạo CRM Lead thành công.'
        )
        return result

    except Exception as e:

        duration_ms = round(time.perf_counter() - start, 4) * 1000

        _write_log(
            fastapi,
            state='error',
            duration_ms=duration_ms,
            function_name='create_crm_lead',
            request_data=lead_data,
            message=str(e)
        )
        fastapi.env.cr.commit()
        raise HTTPException(status_code=400, detail=str(e))

