# Copyright 2022 ACSONE SA/NV
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import warnings
from enum import Enum
from typing import Annotated, Generic, List, Optional, TypeVar, Union
from datetime import date, datetime
from pydantic import AliasChoices, BaseModel, ConfigDict, Field, computed_field, EmailStr
T = TypeVar("T")


class PagedCollection(BaseModel, Generic[T]):
    count: Annotated[
        int,
        Field(
            ...,
            description="Count of items into the system.\n "
            "Replaces the total field which is deprecated",
            validation_alias=AliasChoices("count", "total"),
        ),
    ]
    items: List[T]

    @computed_field()
    @property
    def total(self) -> int:
        return self.count

    @total.setter
    def total(self, value: int):
        warnings.warn(
            "The total field is deprecated, please use count instead",
            DeprecationWarning,
            stacklevel=2,
        )
        self.count = value


class Paging(BaseModel):
    limit: Optional[int] | None = None
    offset: Optional[int] | None = None


#############################################################
# here above you can find models only used for the demo app #
#############################################################
class DemoUserInfo(BaseModel):
    name: str
    display_name: str


class DemoEndpointAppInfo(BaseModel):
    id: int
    name: str
    app: str
    auth_method: str = Field(alias="demo_auth_method")
    root_path: str
    model_config = ConfigDict(from_attributes=True)


class DemoExceptionType(str, Enum):
    user_error = "UserError"
    validation_error = "ValidationError"
    access_error = "AccessError"
    missing_error = "MissingError"
    http_exception = "HTTPException"
    bare_exception = "BareException"


class OrderLine(BaseModel):
    product_id: Union[int] | None = None
    product_uom_qty: Union[float] | None = None
    discount: Union[float] | None = None
    price_unit: Union[float] | None = None
    is_reward_line: Union[bool] | None = None
    reward_id_sam: Union[int] | None = None


class ResPartnerDatas(BaseModel):
    name: Union[str, bool] | None = None
    phone: Union[str, bool] | None = None
    email: Union[str, bool] | None = None

class SaleOrderDatas(BaseModel):
    name: Union[str, bool] | None = None
    partner_id: Union[int] | None = None
    th_status: Union[str, bool] | None = None
    ecm_type: Union[str, bool] | None = None
    th_order_ecm_id: Union[int, bool] | None = None
    th_utm_source: Union[str, bool] | None = None
    state: Union[str, bool] | None = None
    order_lines: Union[List[OrderLine]] | None = None
    th_sale_order: Union[str, bool] | None = None
    partner_info: Union[ResPartnerDatas] | None = None

class SambalaOrderUpdate(BaseModel):
    th_order_ecm_id: Union[int, str]
    payment_method: Union[str, None]
    invoice: bool = False
    email: Union[str, None] = None
    phone: Union[str, None] = None
    tax: Union[str, None] = None
    ecm_type: Union[str, bool] | None = None
    address: Union[str, None] = None
    company: Union[str, None] = None
    name: Union[str, None] = None

class VnpayResult(BaseModel):
    th_order_ecm_id: Union[int, str]
    stage: Union[str, None] = None
    amount: Union[float, int]
    log: Union[str, None] = None
    ecm_type: Union[str, bool] | None = None
    payment_method: Union[str, None]


class APMLeadDatas(BaseModel):
    origin_id: Union[int, bool] | None = None
    source_group_id: Union[int, bool] | None = None
    source_group_name: Union[str, bool] | None = None
    ownership_id: Union[int, bool] | None = None
    dviding_ring_id: Union[int, bool] | None = None
    name: Union[str, bool] | None = None
    email: Union[str, bool] | None = None
    phone: Union[str, bool] | None = None
    campaign: Union[str, bool] | None = None
    product:Union[list[str], bool] | None = None
    channel:Union[str, bool] | None = None
    product_categ:Union[str, bool] | None = None
    create_uid: Union[str, bool] | None = None
    description: Union[str, bool] | None = None

class CRMLeadDatas(BaseModel):
    name: Union[str, bool] | None = None
    th_origin_id: Union[int, bool] | None = None
    th_major_id: Union[int, bool] | None = None
    th_source_group_id: Union[int, bool] | None = None
    th_source_name: Union[str, bool] | None = None
    th_ownership_id: Union[int, bool] | None = None
    th_dividing_ring_id: Union[int, bool] | None = None
    channel: Union[str, bool] | None = None
    phone: Union[str, bool] | None = None
    email: Union[str, bool] | None = None
    description: Union[str, bool] | None = None
    create_uid: Union[str, bool] | None = None
    th_phone2: Union[str, bool] | None = None
    th_admissions_region: Union[str, bool] | None = None
    th_admissions_station: Union[str, bool] | None = None
    th_graduation_system: Union[str, bool] | None = None

class TemplateAccountCreationData(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    sale_id: Optional[str] = None
