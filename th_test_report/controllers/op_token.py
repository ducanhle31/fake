from odoo import http
from odoo.http import request
from odoo.exceptions import UserError
import base64

def buildAuthHeader(user):
    """Trả về header Authorization Basic Auth theo token người dùng"""
    token = user.th_op_access_token  # trường bạn đã lưu vào res.users
    if not token:
        raise UserError("Bạn chưa cấu hình Access Token OpenProject.")
    raw = f"apikey:{token}"
    encoded = base64.b64encode(raw.encode()).decode()
    return {
        "Authorization": f"Basic {encoded}"
    }

class TokenController(http.Controller):

    @http.route('/op_token/get', type='json', auth='user')
    def get_token(self):
        user = request.env.user
        return {
            "name": user.name,
            "login": user.login,
            "token": user.th_op_access_token or ""
        }

    @http.route('/op_token/set', type='json', auth='user')
    def set_token(self, token=None):
        if token is None:
            return {"error": "Token required"}
        user = request.env.user
        user.write({'th_op_access_token': token})
        return { "status": "ok" }
