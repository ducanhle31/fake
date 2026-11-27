# Copyright 2022 ACSONE SA/NV
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import warnings
from enum import Enum
from typing import Annotated, Generic, List, Optional, TypeVar, Union, Dict, Any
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

class OnePayInvoice(BaseModel):
    id: Optional[str] = None

class OnePayUser(BaseModel):
    id: Optional[str] = None
    reference: Optional[str] = None
    name: Optional[str] = None

class OnePayAccount(BaseModel):
    id: Optional[str] = None
    account_number: Optional[str] = None
    bank_name: Optional[str] = None
    swift_code: Optional[str] = None

class OnePayIPN(BaseModel):
    bank_txn_ref: Optional[str] = None
    invoice: Optional[OnePayInvoice] = None
    create_time: Optional[str] = None
    state: Optional[str] = None
    amount: Optional[str] = None
    currency: Optional[str] = None
    remark: Optional[str] = None
    user: Optional[OnePayUser] = None
    account: Optional[OnePayAccount] = None
    merchant_id: Optional[str] = None

class OnePayRequest(BaseModel):
    body: OnePayIPN
    headers: Dict[str, Any]
    url: Optional[str] = None
