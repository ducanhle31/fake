# Copyright 2022 ACSONE SA/NV
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import warnings
from enum import Enum
from typing import Annotated, Generic, List, Optional, TypeVar, Union
from datetime import date, datetime
from pydantic import (
    AliasChoices,
    BaseModel,
    ConfigDict,
    Field,
    computed_field,
    EmailStr,
)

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

class ResponseEndpoint(BaseModel):
    status: str
    message: str
    data: Optional[dict] = None
    error_code: Optional[str] = None

class ThApmData(BaseModel):
    """Schema dữ liệu đồng bộ cơ hội (th.apm) nhận từ B2B"""
    th_uuid: Optional[str] = None
    name: Optional[str] = None
    th_customer_code: Optional[str] = None
    
    th_partner_id: Optional[str] = None
    th_partner_name: Optional[str] = None
    th_partner_reference_id: Optional[str] = None
    th_origin_id: Optional[str] = None
    th_user_id: Optional[str] = None
    th_ownership_unit_id: Optional[str] = None
    th_stage_id: Optional[str] = None
    th_status_category_id: Optional[str] = None
    th_status_detail_id: Optional[str] = None
    th_processing_status_id: Optional[str] = None
    th_campaign_id: Optional[str] = None
    th_source_group_id: Optional[str] = None
    th_channel_id: Optional[str] = None
    th_apm_dividing_ring_id: Optional[str] = None
    
    th_product_ids: Optional[List[str]] = None
    th_product_category_ids: Optional[List[str]] = None
    
    th_partner_phone: Optional[str] = None
    th_partner_email: Optional[str] = None
    th_source_name: Optional[str] = None
    th_description: Optional[str] = None
    th_reason: Optional[str] = None
    th_last_check: Optional[str] = None
    th_utm_source: Optional[str] = None
    th_utm_medium: Optional[str] = None
    th_utm_campaign: Optional[str] = None
    th_utm_term: Optional[str] = None
    th_utm_content: Optional[str] = None
    # Các trường duplicate nhận từ bpm
    th_is_a_duplicate_opportunity: Optional[bool] = None
    th_duplicate_processed_lead: Optional[bool] = None
    th_duplicate_description: Optional[str] = None
    th_duplicate_date: Optional[str] = None
    th_duplicate_type: Optional[str] = None
    th_dup_state: Optional[str] = None
    th_selection_dup_result: Optional[str] = None
    th_dup_need_admin: Optional[bool] = None
    th_is_under_complaint: Optional[bool] = None
    th_is_close_lead: Optional[bool] = None
    th_lead_apm_source_id: Optional[str] = None
    th_estimated_level_up_date: Optional[str] = None
