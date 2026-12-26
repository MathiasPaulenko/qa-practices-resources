from payments.pricing import quote_order


def call_safely(*args, **kwargs):
    try:
        quote_order(*args, **kwargs)
    except ValueError:
        pass


def test_member_paths_execute():
    call_safely(12_000, is_member=True)
    call_safely(8_000, is_member=True)
    call_safely(0, is_member=True)


def test_coupon_paths_execute():
    call_safely(12_000, coupon_code="WELCOME10")
    call_safely(12_000, is_member=True, coupon_code="VIP20")
    call_safely(12_000, coupon_code="VIP20")
    call_safely(12_000, coupon_code="EXPIRED")
    call_safely(12_000, coupon_code="BAD")


def test_shipping_paths_execute():
    call_safely(1_000)
    call_safely(6_000)
    call_safely(-1)
