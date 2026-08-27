from .endpoints.products import router as router_product
from .endpoints.users import router as router_user
from .endpoints.categorys import router as router_category
from .endpoints.carts import router as router_cart
from .endpoints.orders import router as router_order
from .endpoints.favorites import router as router_favorite
from .endpoints.reviews import router as router_review
from .endpoints.promotions import router as router_promotion
from .endpoints.addresses import router as router_address

__all__ = [
            "router_product", "router_user", "router_category", "router_cart",
            "router_order", "router_favorite", "router_review", "router_promotion",
            "router_address"
            ]
