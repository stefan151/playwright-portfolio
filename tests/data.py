from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class Workshop:
    slug: str
    title: str
    shop_url: str
    product_name: str
    product_id: int
    quota_id: int
    quota_name: str
    capacity: int
