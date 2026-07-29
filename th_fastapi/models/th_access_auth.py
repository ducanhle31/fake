# Copyright 2022 ACSONE SA/NV
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, models, fields
import secrets
from datetime import timedelta


class ThAccessUrl(models.Model):
    """
    Chấp thuận các website được phép truy cập vào tài nguyên thông qua API
    """

    _name = "th.access.auth"
    _description = "Chấp nhận lấy token từ hệ thống bên ngoài"

    name = fields.Char('Tên')
    th_is_access = fields.Boolean('Được chấp thuận')
    th_client_id = fields.Char('Client ID')
    th_client_secret = fields.Char('Client secret')
    th_grant_type = fields.Char('Grant Type', default='client_credentials')
    th_token = fields.Char('Token')
    th_token_type = fields.Char('Token Type')
    th_expires_in = fields.Integer('Hiệu lực(s)', default=3600)
    th_expires_at = fields.Datetime('Expires')
    th_fastapi_ids = fields.Many2many('fastapi.endpoint', string="Routers được truy cập")

    _sql_constraints = [
        ("th_client_id_uniq", "unique(th_client_id)", "Client ID phải là duy nhất."),
    ]

    @api.model
    def _generate_secret(self, length: int = 48) -> str:
        return secrets.token_urlsafe(length)

    @api.model
    def _generate_token(self, length: int = 64) -> str:
        return secrets.token_urlsafe(length)

    def _token_is_expired(self) -> bool:
        self.ensure_one()
        return not self.th_expires_at or fields.Datetime.now() >= self.th_expires_at

    def _build_token_vals(self):
        self.ensure_one()
        expires_in = self.th_expires_in or 3600
        return {
            "th_token": self._generate_token(),
            "th_token_type": "Bearer",
            "th_expires_at": fields.Datetime.now() + timedelta(seconds=expires_in),
        }

    def get_valid_token(self):
        self.ensure_one()
        if not self.th_token or self._token_is_expired():
            self.write(self._build_token_vals())
        return {
            "access_token": self.th_token,
            "token_type": self.th_token_type or "Bearer",
            "expires_in": self.th_expires_in or 3600,
        }

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("th_client_secret"):
                vals["th_client_secret"] = self._generate_secret()
        return super().create(vals_list)
