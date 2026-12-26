"""Small payment-pricing module with enough branches to make coverage visible."""

FREE_SHIPPING_THRESHOLD_CENTS = 5_000
MEMBER_DISCOUNT_THRESHOLD_CENTS = 10_000
MEMBER_DISCOUNT_RATE = 0.10
WELCOME_COUPON_RATE = 0.10
VIP_COUPON_RATE = 0.20
STANDARD_SHIPPING_CENTS = 495
VAT_RATE = 0.21


def validate_subtotal(subtotal_cents: int) -> None:
    if subtotal_cents < 0:
        raise ValueError("subtotal_cents must be zero or positive")


def member_discount_cents(subtotal_cents: int, is_member: bool) -> int:
    if not is_member:
        return 0
    if subtotal_cents >= MEMBER_DISCOUNT_THRESHOLD_CENTS:
        return round(subtotal_cents * MEMBER_DISCOUNT_RATE)
    return 0


def coupon_discount_cents(subtotal_cents: int, coupon_code: str | None, is_member: bool) -> int:
    if coupon_code is None:
        return 0
    if coupon_code == "WELCOME10":
        return round(subtotal_cents * WELCOME_COUPON_RATE)
    if coupon_code == "VIP20" and is_member:
        return round(subtotal_cents * VIP_COUPON_RATE)
    if coupon_code in {"VIP20", "WELCOME10", "EXPIRED"}:
        return 0
    raise ValueError(f"unknown coupon: {coupon_code}")


def shipping_cents(discounted_subtotal_cents: int, is_member: bool) -> int:
    if discounted_subtotal_cents == 0:
        return 0
    if is_member or discounted_subtotal_cents >= FREE_SHIPPING_THRESHOLD_CENTS:
        return 0
    return STANDARD_SHIPPING_CENTS


def quote_order(
    subtotal_cents: int,
    *,
    is_member: bool = False,
    coupon_code: str | None = None,
) -> dict[str, int]:
    validate_subtotal(subtotal_cents)
    member_discount = member_discount_cents(subtotal_cents, is_member)
    coupon_discount = coupon_discount_cents(subtotal_cents, coupon_code, is_member)
    discount = min(member_discount + coupon_discount, subtotal_cents)
    discounted_subtotal = subtotal_cents - discount
    shipping = shipping_cents(discounted_subtotal, is_member)
    vat = round(discounted_subtotal * VAT_RATE)
    return {
        "discount_cents": discount,
        "shipping_cents": shipping,
        "vat_cents": vat,
        "total_cents": discounted_subtotal + shipping + vat,
    }
