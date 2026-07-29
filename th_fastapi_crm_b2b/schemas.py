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
    

class ResponseEndpoint(BaseModel):
    status: str = None
    message: str = None
    data: Optional[Dict[str, Any]] = None
    error_code: Optional[str] = None


class MailMessageData(BaseModel):
    author_id: Optional[str] = None
    message_type: Optional[str] = None
    model: Optional[str] = None
    res_id: Optional[str] = None
    body: Optional[str] = None
    th_uuid: Optional[str] = None


class DataNotify(BaseModel):
    th_description: Optional[str] = None
    name: Optional[str] = None

class ThCrmData(BaseModel):
    name: Optional[str] = None
    email_from: Optional[str] = None
    th_uuid: Optional[str] = None
    phone: Optional[str] = None
    partner_id: Optional[str] = None
    partner_name: Optional[str] = None
    stage_id: Optional[str] = None

    function: Optional[str] = None
    user_id: Optional[str] = None
    th_description: Optional[str] = None
    th_last_check: Optional[datetime] = None
    th_customer_code: Optional[str] = None
    th_gender: Optional[str] = None
    th_birthday: Optional[date] = None

    th_phone2: Optional[str] = None

    th_dividing_ring_id: Optional[str] = None
    th_channel_id: Optional[str] = None
    th_source_name: Optional[str] = None
    th_source_group_id: Optional[str] = None
    th_admissions_station_id: Optional[str] = None
    th_admissions_region_id: Optional[str] = None
    th_registration_date: Optional[date] = None
    th_level_up_date: Optional[date] = None
    th_status_group_id: Optional[str] = None
    th_status_detail_id: Optional[str] = None
    th_major_id: Optional[str] = None
    th_graduation_system_id: Optional[str] = None
    th_partner_referred_id: Optional[str] = None
    th_connector_referred_id: Optional[str] = None
    th_affiliate_code: Optional[str] = None
    th_storage: Optional[bool] = None
    th_ownership_id: Optional[str] = None
    th_origin_id: Optional[str] = None
    th_domain_stage_id: Optional[str] = None
    th_tuition_handed: Optional[str] = None
    th_fees: Optional[bool] = None

    th_result: Optional[str] = None
    th_is_a_duplicate_opportunity: Optional[bool] = None
    th_check_admission: Optional[bool] = None
    th_check_partner_referred: Optional[bool] = None
    th_domain_user_id: Optional[str] = None
    th_crm_job: Optional[str] = None
    th_is_refunded_tuition: Optional[bool] = None
    th_duplicate_description: Optional[str] = None
    th_check_crm_phone: Optional[str] = None
    th_check_crm_email: Optional[str] = None
    state: Optional[str] = None
    th_utm_source: Optional[str] = None
    th_utm_medium: Optional[str] = None
    th_utm_campaign: Optional[str] = None
    th_utm_term: Optional[str] = None
    th_utm_content: Optional[str] = None
    th_uuid_form: Optional[str] = None
    th_form_name: Optional[str] = None
    th_self_lead: Optional[bool] = None
    th_dup_need_admin: Optional[bool] = None
    th_date_lead_again: Optional[date] = None
    th_confirm_self_lead: Optional[bool] = None
    team_id: Optional[str] = None

