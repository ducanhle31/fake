# Copyright 2022 ACSONE SA/NV
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import warnings
from enum import Enum
from typing import Annotated, Generic, List, Optional, TypeVar, Dict, Any, Union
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


class ProductResponse(BaseModel):
    product_type: Union[str, bool] | None = None


class CategoryProductResponse(BaseModel):
    categ_type: Union[str, bool] | None = None


class SaleOrderResponse(BaseModel):
    time_start: Optional[Union[str, bool]] = None
    time_end: Optional[Union[str, bool]] = None
    order_type: Optional[Union[str, bool]] = None


class LoyaltyProgramRequest(BaseModel):
    loyal_type: Optional[str]  # Loại chương trình (VMC, VSTEP, ...)


# Định nghĩa schema cho response
class LoyaltyRule(BaseModel):
    rule_sambala_id: int
    product_category_id: int
    product_ids: List[str]
    minimum_qty: int
    minimum_amount: float
    product_domain: str
    reward_point_mode: str
    mode: str
    code: Optional[str]
    reward_point_split: int
    reward_point_amount: int


class LoyaltyReward(BaseModel):
    reward_sambala_id: Optional[int]
    reward_type: str
    discount_mode: Optional[str]
    discount: Optional[float]
    discount_max_amount: Optional[float]
    discount_applicability: Optional[str]
    discount_product_domain: Optional[str]
    reward_product_id: Optional[int]
    reward_product_qty: Optional[int]
    required_points: Optional[int]
    description: Optional[str]


class LoyaltyProgramResponse(BaseModel):
    loyal_sambala_id: Optional[int]
    type_product: Optional[str]
    name: str
    program_type: str
    start_date: str
    date_to: str
    sale_ok: bool
    trigger: str
    limit_usage: int
    is_preorder: bool
    thc_date_to: str
    partner_category_id: Optional[int]
    max_usage_per_customer: int
    loyalty_rules: List[LoyaltyRule]
    loyalty_rewards: List[LoyaltyReward]

class DataReplyProduct(BaseModel):
    status: Optional[str] | None = None,
    message: Optional[str]| None = None,
    th_product_id: Optional[int] | None = None,
    th_product_pro_id: Optional[int] | None = None,
    product_sambala_id:Optional[int] | None = None,

class DataReplyCateg(BaseModel):
    status: Optional[str] | None = None,
    message: Optional[str]| None = None,
    product_categ: Optional[int] | None = None,
    categ_sambala_id:Optional[int] | None = None,

class ReplyQueue(BaseModel):
    model: Optional[str] | None = None
    source: Optional[str] | None = None
    id_log: Optional[int] | None = None
    data_reply_categ: List[DataReplyCateg] | None = None
    data_reply_product: List[DataReplyProduct] | None = None

class Queuedlq(BaseModel):
    action: Optional[str] = None
    model: Optional[str] = None
    source: Optional[str] = None
    reply_to: Optional[str] = None
    id_log: Optional[int] = None
    data: Optional[Union[List[Any], Dict[str, Any]]] = None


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


class InvoiceInfo(BaseModel):
    vat_type: Union[str, bool] | None = None
    buyer_name: Union[str, bool] | None = None
    personal_cccd: Union[str, bool] | None = None
    personal_address: Union[str, bool] | None = None
    company_name: Union[str, bool] | None = None
    company_address: Union[str, bool] | None = None
    company_tax: Union[str, bool] | None = None
    tax_code: Union[str, bool] | None = None
    budget_relation_code: Union[str, bool] | None = None
    invoice_email: Union[str, bool] | None = None
    phone_number: Union[str, bool] | None = None
    citizen_id: Union[str, bool] | None = None
    payment_method: Union[str, bool] | None = None


class SaleOrderDatas(BaseModel):
    name: Union[str, bool] | None = None
    partner_id: Union[int] | None = None
    th_status: Union[str, bool] | None = None
    ecm_type: Union[str, bool] | None = None
    th_order_ecm_id: Union[int, bool] | None = None
    amount_total: Union[float, bool] | None = None
    th_utm_source: Union[str, bool] | None = None
    th_utm_campaign: Union[str, bool] | None = None
    state: Union[str, bool] | None = None
    date_order: Optional[datetime] = None
    order_lines: Union[List[OrderLine]] | None = None
    th_sale_order: Union[str, bool] | None = None
    partner_info: Union[ResPartnerDatas] | None = None
    invoice: Union[bool] | None = None
    invoice_info: Union[InvoiceInfo] | None = None
    ecm_state: Union[str, bool] | None = None

class SaleOrderStateRequest(BaseModel):
    order_type: Union[str, bool] | None = None
    order_sambala_id: int
    ecm_state: Union[str, bool] | None = None
    payment_method: Union[str, bool] | None = None

class InvoiceUpdateStatusRequest(BaseModel):
    """Schema cho request đồng bộ trạng thái xuất hoá đơn từ Sambala => E2."""
    order_sambala_id: int = Field(..., description="ID đơn hàng trên Sambala")
    status: str = Field(..., description="Trạng thái xuất hoá đơn, VD: 'completed'")
    reject_note: Optional[str] = Field(None, description="Lý do từ chối")


# ===== SCHEMAS CHO CHANGE TICKET (ĐỔI HÀNG) =====
class FileAttachment(BaseModel):
    """Schema cho file attachment (image hoặc video)"""
    filename: str = Field(..., description="Tên file")
    mimetype: str = Field(..., description="MIME type, VD: image/jpeg, video/mp4")
    data: str = Field(..., description="Dữ liệu file dạng base64")


class ChangeTicketRequest(BaseModel):
    """Schema cho request tạo phiếu yêu cầu đổi hàng từ E2"""
    order_id: int = Field(..., description="ID đơn hàng trên E2")
    refund_code: str = Field(..., description="Mã đổi hàng")
    new_product_ids: List[int] = Field(..., description="Danh sách ID sản phẩm muốn đổi")
    reason: Optional[str] = Field(default="", description="Lý do đổi hàng")
    image: Optional[List[FileAttachment]] = Field(default=[], description="Danh sách ảnh đính kèm")
    video: Optional[List[FileAttachment]] = Field(default=[], description="Danh sách video đính kèm")
    request_date: Optional[date] = None


# ===== SCHEMAS CHO TIẾP NHẬN CCCD =====
class CitizenIdentityCardRequest(BaseModel):
    """Schema cho request tiếp nhận thông tin và hình ảnh CCCD từ OM'E"""
    cccd_id: str = Field(..., description="Số CCCD")
    full_name: str = Field(..., description="Họ và tên")
    date_of_birth: Union[date, str] = Field(..., description="Ngày sinh (định dạng YYYY-MM-DD)")
    sex: str = Field(..., description="Giới tính (nam/nữ)")
    front_image: Union[FileAttachment, str] = Field(..., description="Ảnh mặt trước CCCD (FileAttachment hoặc chuỗi Base64)")
    back_image: Union[FileAttachment, str] = Field(..., description="Ảnh mặt sau CCCD (FileAttachment hoặc chuỗi Base64)")
    phone: Optional[str] = Field(default=None, description="Số điện thoại khách hàng")
    email: Optional[str] = Field(default=None, description="Email khách hàng")

