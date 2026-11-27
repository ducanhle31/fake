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

class PrmLeadDatas(BaseModel):
    id: Union[int, bool] | None = None
    name: Union[str, bool] | None = None
    th_partner_id: Union[int, bool] | None = None
    th_ownership_unit_id: Union[int, bool] | None = None
    th_stage_id: Union[int, bool] | None = None
    th_description: Union[str, bool] | None = None
    th_partner_reference_id: Union[int, bool] | None = None
    th_partner_code: Union[str, bool] | None = None
    th_partner_phone: Union[str, bool] | None = None
    th_partner_email: Union[str, bool] | None = None
    th_partner_phone2: Union[str, bool] | None = None
    th_partner_level: Union[str, bool] | None = None
    th_cooperation_program: Union[str, bool] | None = None
    th_ownership_code: Union[str, bool] | None = None
    th_affiliate_code: Union[str, bool] | None = None
    th_phone: Union[str, bool] | None = None
    th_email: Union[str, bool] | None = None
    th_customer: Union[str, bool] | None = None
    domain: Union[List, bool] | None = None
    context: Union[dict, bool] | None = None


class APMLeadDatas(BaseModel):
    # name: Union[str, bool]
    th_ownership_unit_id: Union[int, bool] | None = None
    th_origin_id: Union[int, bool] | None = None
    th_description: Union[str, bool] | None = None
    th_status_category_id: Union[int, bool] | None = None
    th_status_detail_id: Union[int, bool] | None = None
    th_channel_id: Union[int, bool] | None = None
    th_source_group_id: Union[int, bool] | None = None
    th_stage_id: Union[int, bool] | None = None
    th_last_check: Union[datetime, bool] | None = None
    th_partner_reference_id: Union[int, bool] | None = None
    th_level_up_date: Union[date, bool] | None = None
    th_partner_id: Union[int, bool] | None = None
    th_campaign_id: Union[int, bool] | None = None
    # th_product_category_ids: Union[list[int], bool]
    th_product_ids: Union[list[int], bool] | None = None
    th_apm_team_id: Union[int, bool] | None = None

class CandidateRequest(BaseModel):
    partner_name: str
    th_date_of_birth:  Optional[str] = None
    partner_phone: str
    email_from:  Optional[str] = None
    th_area_id: Optional[str] = None
    job_id: Optional[str] = None
    th_channel_id: Optional[str] = None
    th_cv_attachment: Optional[str] = None