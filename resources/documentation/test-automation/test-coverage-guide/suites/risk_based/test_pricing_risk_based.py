import pytest

from payments.pricing import quote_order


def test_member_discount_starts_at_exactly_10000_cents():
    quote = quote_order(10_000, is_member=True)

    assert quote["discount_cents"] == 1_000
    assert quote["total_cents"] == 10_890


def test_member_one_cent_below_threshold_gets_no_discount():
    quote = quote_order(9_999, is_member=True)

    assert quote["discount_cents"] == 0
    assert quote["total_cents"] == 12_099


def test_high_value_member_order_combines_discount_and_free_shipping():
    quote = quote_order(12_000, is_member=True)

    assert quote["discount_cents"] == 1_200
    assert quote["shipping_cents"] == 0
    assert quote["total_cents"] == 13_068


def test_zero_order_charges_nothing():
    assert quote_order(0, is_member=True)["total_cents"] == 0


def test_welcome_coupon_discount_is_applied_before_vat():
    quote = quote_order(12_000, coupon_code="WELCOME10")

    assert quote["discount_cents"] == 1_200
    assert quote["vat_cents"] == 2_268
    assert quote["total_cents"] == 13_068


def test_vip_member_coupon_stacks_with_member_discount():
    quote = quote_order(12_000, is_member=True, coupon_code="VIP20")

    assert quote["discount_cents"] == 3_600
    assert quote["total_cents"] == 10_164


def test_vip_coupon_without_membership_does_not_discount():
    assert quote_order(12_000, coupon_code="VIP20")["discount_cents"] == 0


def test_expired_coupon_is_ignored():
    assert quote_order(12_000, coupon_code="EXPIRED")["discount_cents"] == 0


def test_unknown_coupon_is_rejected_before_charging():
    with pytest.raises(ValueError, match="unknown coupon: BAD"):
        quote_order(12_000, coupon_code="BAD")


def test_small_order_pays_standard_shipping_once():
    quote = quote_order(1_000)

    assert quote["shipping_cents"] == 495
    assert quote["total_cents"] == 1_705


def test_free_shipping_starts_at_exactly_5000_cents():
    quote = quote_order(5_000)

    assert quote["shipping_cents"] == 0
    assert quote["total_cents"] == 6_050


def test_one_cent_below_free_shipping_pays_495():
    assert quote_order(4_999)["shipping_cents"] == 495


def test_negative_subtotal_is_rejected():
    with pytest.raises(ValueError, match="zero or positive"):
        quote_order(-1)
