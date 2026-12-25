from typing import Literal
from pydantic import BaseModel, Field


class LineItem(BaseModel):
    description: str
    qty: float
    unit_price: float
    line_total: float


class Invoice(BaseModel):
    invoice_number: str
    date: str
    vendor_name: str
    vendor_gstin: str
    place_of_supply: str  # e.g., "Karnataka" (same state -> CGST+SGST, else IGST)
    items: list[LineItem]
    taxable_value: float
    gst_rate: float  # e.g., 18.0 for 18%
    cgst: float = 0.0
    sgst: float = 0.0
    igst: float = 0.0
    grand_total: float
    tax_type: Literal["INTRA", "INTER"] = "INTRA"
    model_confidence: float = Field(..., ge=0.0, le=1.0)
    note: str = ""
