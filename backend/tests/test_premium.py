from types import SimpleNamespace
from decimal import Decimal

from app.services.premium import TRANSFER_TOPIC, matching_transfer, payment_amount_for_order, recipient_topic


def test_payment_amount_is_unique_and_uses_six_decimal_token_units():
    amount, atomic = payment_amount_for_order(Decimal("19.99"), 42)
    assert amount == Decimal("19.990042")
    assert atomic == 19990042


def test_recipient_topic_is_32_byte_erc20_topic():
    topic = recipient_topic("0xc5e767F25846794eb9E00772f0ef4B50b1CCbE47")
    assert topic.startswith("0x")
    assert len(topic) == 66
    assert topic.endswith("c5e767f25846794eb9e00772f0ef4b50b1ccbe47")


def test_matching_transfer_requires_contract_recipient_and_exact_amount():
    config = {"token": "0xc2132d05d31c914a87c6611c10748aeb04b58e8f", "receiver": "0xc5e767f25846794eb9e00772f0ef4b50b1ccbe47"}
    amount = 19990042
    log = {"address": config["token"], "topics": [TRANSFER_TOPIC, "0x" + "0" * 64, recipient_topic(config["receiver"])], "data": hex(amount)}
    assert matching_transfer(log, config, amount)
    assert not matching_transfer({**log, "data": hex(amount + 1)}, config, amount)
    assert not matching_transfer({**log, "address": "0x0000000000000000000000000000000000000000"}, config, amount)
