# Copyright 2022 ACSONE SA/NV
# License LGPL-3.0 or later (http://www.gnu.org/licenses/LGPL).

from typing import TYPE_CHECKING, Annotated

from odoo.api import Environment
from odoo.exceptions import AccessDenied

from odoo.addons.base.models.res_partner import Partner
from odoo.addons.base.models.res_users import Users

from fastapi import Depends, Header, HTTPException, Query, status, Request
from fastapi.security import HTTPBasic, HTTPBasicCredentials, OAuth2PasswordBearer

from odoo.addons.fastapi.context import odoo_env_ctx
from .schemas import Paging

from odoo.addons.fastapi.models.fastapi_endpoint import FastapiEndpoint as ThFastapi
from datetime import datetime

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/v1/api/token")


def company_id() -> int | None:
    """This method may be overriden by the FastAPI app to set the allowed company
    in the Odoo env of the endpoint. By default, the company defined on the
    endpoint record is used.
    """
    return None


def odoo_env(company_id: Annotated[int | None, Depends(company_id)]) -> Environment:
    env = odoo_env_ctx.get()
    if company_id is not None:
        env = env(context=dict(env.context, allowed_company_ids=[company_id]))

    yield env


# Gọi vào fastapi
def fastapi_endpoint_impl() -> ThFastapi:
    """This method has to be overriden when you create your fastapi app
    to declare the way your partner will be provided. In some case, this
    partner will come from the authentication mechanism (ex jwt token) in other cases
    it could comme from a lookup on an email received into an HTTP header ...
    See the fastapi_endpoint_demo for an example"""


def authenticated_fastapi_env(
    fastapi: Annotated[ThFastapi, Depends(fastapi_endpoint_impl)],
) -> Environment:
    """Return an environment with the authenticated partner id in the context"""
    return fastapi.with_context(authenticated_partner_id=fastapi.id).env


# sử dụng cho router
def authenticated_fastapi_endpoint(
    fastapi: Annotated[ThFastapi, Depends(fastapi_endpoint_impl)],
    fastapi_env: Annotated[Environment, Depends(authenticated_fastapi_env)],
) -> ThFastapi:
    return fastapi_env["fastapi.endpoint"].browse(fastapi.id)


def paging(
    page: Annotated[int, Query(gte=1)] = 1, page_size: Annotated[int, Query(gte=1)] = 80
) -> Paging:
    """Return a Paging object from the page and page_size parameters"""
    return Paging(limit=page_size, offset=(page - 1) * page_size)

def accept_language(
    accept_language: Annotated[
        str | None,
        Header(
            alias="Accept-Language",
            description="The Accept-Language header is used to specify the language "
            "of the content to be returned. If a language is not available, the "
            "server will return the content in the default language.",
        ),
    ] = None,
) -> str:
    """This dependency is used at application level to document the way the language
    to use for the response is specified. The header is processed outside of the
    fastapi app to initialize the odoo environment with the right language.
    """
    return accept_language


def accept_api_key(
    accept_api_key: Annotated[
        str | None,
        Header(
            alias="api-key",
            description="The Accept-Language header is used to specify the key ",
        ),
    ] = None,
) -> str:
    return accept_api_key


def get_current_client(
    token: Annotated[str, Depends(oauth2_scheme)],
    env: Annotated[Environment, Depends(odoo_env)],
    request: Request,
):

    path_parts = request.url.path.strip("/").split("/")  # ví dụ: ['v1', 'crm1', 'demo']
    possible_paths = [
        "/" + "/".join(path_parts[:i]) for i in range(len(path_parts), 1, -1)
    ]
    root_path = None
    for path in possible_paths:
        if env["fastapi.endpoint"].sudo().search_count([("root_path", "=", path)]) == 1:
            root_path = path
            break
    fastapi = (
        env["fastapi.endpoint"].sudo().search([("root_path", "=", root_path)], limit=1)
    )
    access = env["th.access.auth"].search(
        [("th_token", "=", token), ("th_fastapi_ids", "=", fastapi.id)], limit=1
    )
    if not access:
        raise HTTPException(status_code=401, detail="Invalid token")

    if access.th_expires_at and datetime.now() > access.th_expires_at:
        raise HTTPException(status_code=401, detail="Token expired")

    return fastapi
