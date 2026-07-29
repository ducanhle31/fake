# Copyright 2022 ACSONE SA/NV
# License LGPL-3.0 or later (http://www.gnu.org/licenses/LGPL).

from io import BytesIO
from odoo.http import Dispatcher, request

from odoo.addons.fastapi.fastapi_dispatcher import FastApiDispatcher as Fast


class FastApiDispatcher(Fast):
    routing_type = "fastapi"

    def dispatch(self, endpoint, args):
        self.request.params = {}
        environ = self._get_environ()
        path_parts = environ["PATH_INFO"].strip("/").split("/")  # ví dụ: ['v1', 'crm1', 'demo']
        fastapi_endpoint = self.request.env["fastapi.endpoint"].sudo()
        # Ưu tiên tìm từ dài đến ngắn
        possible_paths = ["/" + "/".join(path_parts[:i]) for i in range(len(path_parts), 1, -1)]
        first_path = path_parts[0] if path_parts else None
        possible_paths = [first_path] + possible_paths

        root_path = None
        for path in possible_paths:
            if fastapi_endpoint.search_count([("root_path", "=", path)]) == 1:
                root_path = path
                break
        if not root_path and first_path:
            if fastapi_endpoint.search_count([("root_path", "=", "/" + first_path)]) == 1:
                root_path = "/" + first_path

        if not root_path:
            raise Exception("No matching root_path for incoming request: %s" % environ["PATH_INFO"])
        app = fastapi_endpoint.get_app(root_path)
        uid = fastapi_endpoint.get_uid(root_path)
        data = BytesIO()
        with self._manage_odoo_env(uid):
            for r in app(environ, self._make_response):
                data.write(r)
            if self.inner_exception:
                raise self.inner_exception
            return self.request.make_response(
                data.getvalue(), headers=self.headers, status=self.status
            )


