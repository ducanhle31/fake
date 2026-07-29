from odoo import fields, models, api

class CrmLead(models.Model):
    _inherit = "crm.lead"

    @api.model
    def get_or_create_partner(self, name, phone, email, phone2):
        """Tối ưu domain dùng 'in'"""
        phones = []
        if phone:
            phones.extend([str(phone).strip(), str(phone)])
        if phone2:
            phones.extend([str(phone2).strip(), str(phone2)])

        # Loại bỏ trùng
        phones = list(dict.fromkeys(phones))

        if not phones:
            return self.env['res.partner'].create({
                "name": name,
                "email": email or False,
            })

        domain = [
            '|',
            ('phone', 'in', phones),
            ('th_phone2', 'in', phones)
        ]
        partner = self.env['res.partner'].search(domain, limit=1)
        if not partner:
            partner = self.env['res.partner'].create({
                "name": name,
                "phone": str(phone),
                "email": email or '',
                "th_phone2": phone2 or False
            })
        return partner

    @api.model
    def create_crm_lead(self, records, partner):
        env = self.env
        # Chuẩn hóa dữ liệu đầu vào
        region_name = (records.th_admissions_region or "").strip()
        station_name = (records.th_admissions_station or "").strip()
        graduation_name = (records.th_graduation_system or "").strip()

        def _search_id(model, domain):
            """Trả về id hoặc False"""
            record = env[model].search(domain, limit=1)
            return record.id if record else False

        # Lookup dữ liệu
        status_group_id = _search_id(
            "th.status.category",
            [("name", "=", "Chưa xử lý.CRM")]
        )

        status_detail_id = _search_id(
            "th.status.detail",
            [("name", "=", "Chưa xử lý.CRM")]
        )

        channel_id = (
            _search_id(
                "th.info.channel",
                [("name", "=", records.channel)]
            )
            if records.channel
            else False
        )

        create_user = env["res.users"].search(
            [("name", "=", records.create_uid)],
            limit=1
        )

        admissions_region_id = (
            _search_id(
                "th.admissions.region",
                [("name", "=ilike", region_name)]
            )
            if region_name
            else False
        )

        admissions_station_id = (
            _search_id(
                "th.admissions.station",
                [("name", "=ilike", station_name)]
            )
            if station_name
            else False
        )

        graduation_system_id = (
            _search_id(
                "th.graduation.system",
                [("name", "=ilike", graduation_name)]
            )
            if graduation_name
            else False
        )
        values = {
            "partner_id": partner.id,
            "email_from": records.email,
            "phone": records.phone,
            "th_origin_id": records.th_origin_id or False,
            "th_major_id": records.th_major_id or False,
            "th_ownership_id": records.th_ownership_id or False,
            "th_channel_id": channel_id,
            "th_dividing_ring_id": records.th_dividing_ring_id or False,
            "th_status_group_id": status_group_id,
            "th_status_detail_id": status_detail_id,
            "th_source_group_id": records.th_source_group_id or False,
            "th_source_name": records.th_source_name or False,
            "th_description": records.description or False,
            "th_admissions_region_id": admissions_region_id,
            "th_admissions_station_id": admissions_station_id,
            "th_graduation_system_id": graduation_system_id,
        }

        if not values.get('th_dividing_ring_id', False) and not values.get('user_id', False):
            values['user_id'] = self.env.user.id
        
        lead = self.with_user(create_user).sudo().create(values)
        return {"lead_id": [lead.id], "status_dup": lead.th_duplicate_description}

