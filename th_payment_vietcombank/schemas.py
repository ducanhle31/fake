# Copyright 2022 ACSONE SA/NV
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
import warnings
from enum import Enum
from typing import Annotated, Generic, List, Optional, TypeVar, Union, Literal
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

# Dùng cho Request
class ContextRqType(BaseModel):
    channelId: str = Field(max_length=15, min_length=1)
    channelRefNumber: str = Field(max_length=40, min_length=1)
    requestDateTime: str = Field(max_length=19, min_length=1)

class PayloadBillinfoRq(BaseModel):
    providerId: str = Field(max_length=35, min_length=1)
    serviceId: str = Field(max_length=35, min_length=1)
    customerCode: str = Field(max_length=35, min_length=1)

class BillInfoRqType(BaseModel):
    context: ContextRqType
    payload: PayloadBillinfoRq
    signature: str = Field(max_length=2048, min_length=1)

# Dùng cho Response
class ContextRsType(BaseModel):
    channelId: str = Field(max_length=15, min_length=1)
    channelRefNumber: str = Field(max_length=40, min_length=1)
    requestDateTime: str = Field(max_length=19, min_length=1)
    responseMsgId: str = Field(max_length=35, min_length=1)
    status: Literal["SUCCESS", "FAILURE"]
    errorCode: int
    errorMessage: Union[str, None] = Field(None, max_length=4000)

class AddnlFieldType(BaseModel):
    fieldId: str = Field(max_length=100, min_length=1)
    fieldValue: str = Field(max_length=256, min_length=1)

class BillType(BaseModel):
    billId: str = Field(max_length=35, min_length=1)
    amount: str = Field(max_length=20, min_length=1)
    addnlFields: List[AddnlFieldType] = Field(default=None)

class PayloadBillinfoRs(BaseModel):
    customerCode: str = Field(max_length=35, min_length=1)
    bills: List[BillType] = None

class BillInfoRsType(BaseModel):
    context: ContextRsType
    payload: PayloadBillinfoRs
    signature: str = Field(max_length=2048, min_length=1)


# Dùng cho request 
class PayloadBillPaymentRq(BaseModel):
    providerId: str = Field(max_length=35, min_length=1)
    serviceId: str = Field(max_length=35, min_length=1)
    customerCode: str = Field(max_length=35, min_length=1)
    totalPaymentAmount: str = Field(max_length=24, min_length=1)
    internalTransactionRefNo: str = Field(max_length=40, min_length=1)
    bills: List[BillType]

class BillPaymentRqType(BaseModel):
    context: ContextRqType
    payload: PayloadBillPaymentRq
    signature: str = Field(max_length=2048, min_length=1)

# Dùng cho Response
class BillTypeRs(BaseModel):
    billId: str = Field(max_length=35, min_length=1)
    amount: str = Field(max_length=20, min_length=1)
    billErrCode: str = Field(max_length=20, min_length=1)
    billErrDesc: str = Field(default=None, max_length=4000)

class PayloadBillPaymentRs(BaseModel):
    providerId: str
    serviceId: str
    bills: List[BillTypeRs] = None
class BillPaymentRsType(BaseModel):
    context: ContextRsType
    payload: PayloadBillPaymentRs
    signature: str = Field(max_length=2048, min_length=1)
