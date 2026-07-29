from typing import Annotated
from odoo.exceptions import UserError
from ..schemas import  APMLeadDatas
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Path
from ..dependencies import authenticated_fastapi_endpoint
from odoo.addons.fastapi.models.fastapi_endpoint import FastapiEndpoint as ThFastapi
import time

router = APIRouter(tags=["apm"])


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


@router.post("/api/apmleads")
def create_lead_formio(
        data: dict,
        fastapi: Annotated[ThFastapi, Depends(authenticated_fastapi_endpoint)],
        background_tasks: BackgroundTasks
):
    start = time.perf_counter()
    try:
        if fastapi:
            vals = data
            th_origin = False
            th_source_group_id = False
            th_partner_referred_id = False
            th_channel_id = fastapi.env['th.info.channel'].search([('uuid', '=', vals.get('th_channel_id'))], limit=1).id if vals.get('th_channel_id') else fastapi.env.ref('th_setup_parameters.th_channel_unknown').id
            th_ownership = fastapi.env['th.ownership.unit'].search(
                [('th_code', '=', vals.get('context').get('th_ownership_code'))], limit=1
            )
            check_module = fastapi.env['ir.config_parameter'].sudo().get_param('th_check_partner_module')

            # Xử lý th_origin từ th_warehouse_code
            if vals.get('th_warehouse_code', False):
                th_origin = fastapi.env['th.origin'].search(
                    [('th_code', '=', vals.get('th_warehouse_code'))], limit=1
                )

            # Xử lý th_source_group_id từ th_utm_source
            if vals.get('th_utm_source', False):
                th_source_group = fastapi.env['th.source.group'].search(
                    [('name', '=', vals.get('th_utm_source', False))], limit=1
                )
                if th_source_group:
                    th_source_group_id = th_source_group.id
                else:
                    th_source_group_id = fastapi.env['th.source.group'].create({
                        'name': vals.get('th_utm_source', False),
                    }).id
            # Xử lý th_partner_referred_id từ th_affiliate_code
            if vals.get('th_affiliate_code', False):
                th_partner_referred_id = fastapi.env['res.partner'].search(
                    [('th_affiliate_code', '=', vals.get('th_affiliate_code'))], limit=1
                )
            domain = []
            if vals.get('th_phone', False):
                domain = ['|', ('phone', '=', vals.get('th_phone')), ('th_phone2', '=', vals.get('th_phone'))]
            if vals.get('th_email', False):
                if domain:
                    domain = ['|'] + domain + [('email', '=', vals.get('th_email'))]
                else:
                    domain = [('email', '=', vals.get('th_email'))]
            if check_module:
                domain.append(('th_module_ids', 'in', fastapi.env.ref('th_setup_parameters.th_apm_module').ids))

            partner_aff = False
            if domain:
                partner_aff = fastapi.env['res.partner'].search(domain, limit=1)

                if partner_aff:
                    if partner_aff.phone and not partner_aff.th_phone2 and vals.get('th_phone',
                                                                                    False) and partner_aff.phone != vals.get(
                            'th_phone', False):
                        partner_aff.write({'th_phone2': vals.get('th_phone')})
                    elif not partner_aff.phone and vals.get('th_phone', False):
                        partner_aff.write({'phone': vals.get('th_phone')})
                    elif (partner_aff.th_phone2 and partner_aff.phone and vals.get('th_phone', False)
                          and vals.get('th_phone', False) not in [partner_aff.th_phone2, partner_aff.phone]):
                        from markupsafe import Markup
                        partner_aff.write({
                            'comment': Markup(
                                (partner_aff.comment or '') + 'Số điện thoại mới: ' + vals.get('th_phone', False)
                            )
                        })

            campaign = fastapi.env['th.apm.campaign'].search(
                [('id', '=', fastapi.env.ref('th_apm.campaign_lead_formio').id)], limit=1
            )
            if not partner_aff:
                partner_aff = fastapi.env['res.partner'].create({
                    'name': vals.get('th_customer', vals.get('th_phone', 'Khách hàng mới')),
                    'phone': vals.get('th_phone', False),
                    'email': vals.get('th_email', False),
                    'th_module_ids': [(4, fastapi.env.ref('th_setup_parameters.th_apm_module').id)],
                })

            # Chuẩn bị dữ liệu cho opportunity mới
            new_opportunity = {
                'th_opportunity_aff_id': vals.get('id', False),
                'th_partner_id': partner_aff.id,
                'th_campaign_id': campaign.id if campaign else False,
                'th_apm_email': vals.get('th_email', False),
                'th_apm_phone': vals.get('th_phone', False),
                'th_origin_id': th_origin.id if th_origin else False,
                'th_partner_reference_id': th_partner_referred_id.id if th_partner_referred_id else False,
                'th_ownership_unit_id': th_ownership.id if th_ownership else False,
                'th_description': vals.get('th_description', False),
                'th_status_category_id': fastapi.env.ref('th_apm.th_no_process_category').id,
                'th_utm_source': vals.get('th_utm_source', False),
                'th_utm_medium': vals.get('th_utm_medium', False),
                'th_utm_campaign': vals.get('th_utm_campaign', False),
                'th_utm_term': vals.get('th_utm_term', False),
                'th_utm_content': vals.get('th_utm_content', False),
                'th_source_group_id': th_source_group_id,
                'th_channel_id': th_channel_id,
            }

            if vals.get("context").get('th_form_id') and vals.get("context").get('aff_apm_lead'):
                th_formio_pro_id = fastapi.env['th.formio.builder.field.aff.default'].search(
                    [('th_uuid', '=', vals.get("context").get('th_form_id'))], limit=1
                )
                if th_formio_pro_id:
                    new_opportunity.update({
                        'th_apm_team_id': th_formio_pro_id.action_assign_leads_apm(),
                        'th_apm_dividing_ring_id': th_formio_pro_id.th_apm_dividing_ring_id.id if th_formio_pro_id.th_apm_dividing_ring_id else False,
                    })

            # Tạo APM lead
            apm_lead = fastapi.env['th.apm'].sudo().create(new_opportunity)

            result = {}
            if vals.get('id', False) and apm_lead:
                result = {
                    'apm_id': apm_lead.id,
                    'duplicate': False,
                }
            result['th_processing_time'] = round(time.perf_counter() - start, 4) * 1000

            _write_log(
                fastapi,
                state='success',
                duration_ms=result['th_processing_time'],
                function_name='create_lead_formio',
                request_data=data,
                message='Tạo APM Lead thành công.'
            )

            return result

            
    except Exception as e:
        duration_ms = round(time.perf_counter() - start, 4) * 1000

        _write_log(
            fastapi,
            state='error',
            duration_ms=duration_ms,
            function_name='create_lead_formio',
            request_data=data,
            message=str(e)
        )
        fastapi.env.cr.commit()
        raise HTTPException(status_code=400, detail=str(e))
