from pydantic import BaseModel, Field


class CartRequest(BaseModel):
    customer_id: str = Field(min_length=3, max_length=100)
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=100)


class CheckoutRequest(BaseModel):
    customer_id: str = Field(min_length=3, max_length=100)
