from payments.pricing import quote_order


def test_standard_member_order():
    quote = quote_order(12_000, is_member=True)

    assert quote["total_cents"] == 13_068
    assert quote["shipping_cents"] == 0
