import pytest

from payments.pricing import quote_order


def test_high_value_member_gets_discount_and_free_shipping():
    quote = quote_order(12_000, is_member=True)

    assert quote["discount_cents"] == 1_200
    assert quote["shipping_cents"] == 0


def test_low_value_member_has_no_discount():
    quote = quote_order(8_000, is_member=True)

    assert quote["discount_cents"] == 0
    assert quote["shipping_cents"] == 0


def test_zero_member_order_has_no_shipping_charge():
    quote = quote_order(0, is_member=True)

    assert quote["total_cents"] == 0


def test_welcome_coupon_discounts_non_member_order():
    quote = quote_order(12_000, coupon_code="WELCOME10")

    assert quote["discount_cents"] == 1_200


def test_vip_coupon_discounts_member_order():
    quote = quote_order(12_000, is_member=True, coupon_code="VIP20")

    assert quote["discount_cents"] == 3_600


def test_vip_coupon_without_member_status_is_ignored():
    quote = quote_order(12_000, coupon_code="VIP20")

    assert quote["discount_cents"] == 0


def test_expired_coupon_is_ignored():
    quote = quote_order(12_000, coupon_code="EXPIRED")

    assert quote["discount_cents"] == 0


def test_unknown_coupon_is_rejected():
    with pytest.raises(ValueError, match="unknown coupon"):
        quote_order(12_000, coupon_code="BAD")


def test_small_order_pays_standard_shipping():
    quote = quote_order(1_000)

    assert quote["shipping_cents"] == 495


def test_large_order_gets_free_shipping():
    quote = quote_order(6_000)

    assert quote["shipping_cents"] == 0


def test_negative_subtotal_is_rejected():
    with pytest.raises(ValueError, match="zero or positive"):
        quote_order(-1)
