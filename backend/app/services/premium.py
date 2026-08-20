"""Licença local e verificação de pagamentos ERC-20, sem carteira custodial."""
from __future__ import annotations

from datetime import timedelta
from decimal import Decimal, ROUND_DOWN
import os
import re

import httpx
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from ..models import Client, PaymentOrder, Scan, now_utc

POLYGON_CHAIN_ID = 137
USDT0_TOKEN_ADDRESS = "0xc2132d05d31c914a87c6611c10748aeb04b58e8f"
TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
ADDRESS_RE = re.compile(r"^0x[a-fA-F0-9]{40}$")
HASH_RE = re.compile(r"^0x[a-fA-F0-9]{64}$")


class PaymentVerificationError(RuntimeError):
    pass


def payment_config() -> dict:
    receiver = os.getenv("ZEUS_PREMIUM_POLYGON_RECEIVER", "0xc5e767F25846794eb9E00772f0ef4B50b1CCbE47").lower()
    token = os.getenv("ZEUS_POLYGON_USDT0_TOKEN", USDT0_TOKEN_ADDRESS).lower()
    if not ADDRESS_RE.match(receiver) or not ADDRESS_RE.match(token):
        raise PaymentVerificationError("A configuração de carteira ou token Polygon não é válida")
    return {
        "chain_id": POLYGON_CHAIN_ID,
        "receiver": receiver,
        "token": token,
        "rpc_url": os.getenv("ZEUS_POLYGON_RPC_URL", "https://polygon-rpc.com").strip(),
        "base_price": Decimal(os.getenv("ZEUS_PREMIUM_PRICE_USDT", "19.99")),
        "premium_days": int(os.getenv("ZEUS_PREMIUM_DAYS", "30")),
        "min_confirmations": max(1, int(os.getenv("ZEUS_POLYGON_MIN_CONFIRMATIONS", "12"))),
        "free_client_limit": max(1, int(os.getenv("ZEUS_FREE_CLIENT_LIMIT", "1"))),
        "free_scan_limit_30d": max(1, int(os.getenv("ZEUS_FREE_SCAN_LIMIT_30D", "3"))),
    }


def rpc_call(config: dict, method: str, params: list) -> object:
    try:
        response = httpx.post(config["rpc_url"], json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, timeout=12)
        response.raise_for_status()
        body = response.json()
    except (httpx.HTTPError, ValueError) as error:
        raise PaymentVerificationError("Não foi possível consultar a rede Polygon no momento") from error
    if body.get("error"):
        raise PaymentVerificationError("A rede Polygon recusou a consulta de pagamento")
    return body.get("result")


def polygon_block(config: dict) -> int:
    chain = rpc_call(config, "eth_chainId", [])
    if int(str(chain), 16) != config["chain_id"]:
        raise PaymentVerificationError("O endpoint configurado não pertence à Polygon PoS")
    return int(str(rpc_call(config, "eth_blockNumber", [])), 16)


def payment_amount_for_order(base_price: Decimal, order_id: int) -> tuple[Decimal, int]:
    # O acréscimo em micros de USDT cria um valor único por pedido sem alterar materialmente o preço.
    amount = (base_price + (Decimal(order_id % 1_000_000) / Decimal(1_000_000))).quantize(Decimal("0.000001"), rounding=ROUND_DOWN)
    return amount, int(amount * Decimal(1_000_000))


def recipient_topic(address: str) -> str:
    return "0x" + ("0" * 24) + address.removeprefix("0x").lower()


def matching_transfer(log: dict, config: dict, amount_atomic: int) -> bool:
    topics = log.get("topics") or []
    if len(topics) < 3 or str(log.get("address", "")).lower() != config["token"]:
        return False
    if str(topics[0]).lower() != TRANSFER_TOPIC or str(topics[2]).lower() != recipient_topic(config["receiver"]):
        return False
    try:
        return int(str(log.get("data", "0x0")), 16) == amount_atomic
    except ValueError:
        return False


def order_payload(order: PaymentOrder, config: dict) -> dict:
    return {
        "id": order.id, "plan": order.plan, "status": order.status, "network": "Polygon PoS", "chain_id": order.chain_id,
        "token_symbol": "USDT0", "token_address": order.token_address, "receiver_address": order.receiver_address,
        "amount_usdt": f"{Decimal(order.amount_atomic) / Decimal(1_000_000):.6f}", "amount_atomic": order.amount_atomic,
        "required_confirmations": order.required_confirmations, "confirmations": order.confirmations, "transaction_hash": order.transaction_hash,
        "expires_at": order.expires_at, "confirmed_at": order.confirmed_at, "premium_until": order.premium_until,
        "instructions": "Envie exatamente o valor indicado em USDT0 na Polygon para a carteira exibida. O sistema verifica contrato, destinatário, valor, sucesso e confirmações; nunca informe sua seed phrase ou chave privada.",
    }


def active_license(db: Session, config: dict | None = None) -> PaymentOrder | None:
    now = now_utc()
    return db.scalar(select(PaymentOrder).where(PaymentOrder.status == "CONFIRMED", PaymentOrder.premium_until > now).order_by(PaymentOrder.premium_until.desc()))


def premium_enforcement_enabled() -> bool:
    return os.getenv("ZEUS_PREMIUM_ENFORCEMENT", "true").strip().lower() not in {"0", "false", "no", "off"}


def license_payload(db: Session) -> dict:
    config = payment_config()
    active = active_license(db, config)
    return {
        "plan": "PREMIUM" if active else "FREE", "premium_until": active.premium_until if active else None,
        "limits": {"clients": None if active else config["free_client_limit"], "scans_per_30_days": None if active else config["free_scan_limit_30d"], "pdf_reports": bool(active), "image_search": bool(active)},
        "premium": {"clients": "Ilimitados", "scans": "Ilimitadas", "pdf_reports": True, "image_search": True, "duration_days": config["premium_days"]},
        "payment": {"network": "Polygon PoS", "token_symbol": "USDT0", "token_address": config["token"], "receiver_address": config["receiver"], "base_price_usdt": f"{config['base_price']:.2f}", "min_confirmations": config["min_confirmations"]},
    }


def require_premium(db: Session, feature: str) -> None:
    if not premium_enforcement_enabled():
        return
    if active_license(db):
        return
    raise PaymentVerificationError(f"O recurso {feature} requer o plano Premium confirmado. Crie um pedido e aguarde a confirmação on-chain.")


def enforce_client_limit(db: Session) -> None:
    if not premium_enforcement_enabled():
        return
    license_item = active_license(db)
    config = payment_config()
    if not license_item and (db.scalar(select(func.count(Client.id))) or 0) >= config["free_client_limit"]:
        raise PaymentVerificationError("O plano básico permite um cliente. Confirme o plano Premium para cadastrar mais clientes.")


def enforce_scan_limit(db: Session) -> None:
    if not premium_enforcement_enabled():
        return
    license_item = active_license(db)
    config = payment_config()
    if license_item:
        return
    since = now_utc() - timedelta(days=30)
    count = db.scalar(select(func.count(Scan.id)).where(Scan.started_at >= since)) or 0
    if count >= config["free_scan_limit_30d"]:
        raise PaymentVerificationError("O plano básico atingiu o limite de auditorias dos últimos 30 dias. Confirme o plano Premium para continuar.")


def create_payment_order(db: Session) -> PaymentOrder:
    config = payment_config()
    created_block = polygon_block(config)
    order = PaymentOrder(plan="PREMIUM", status="PENDING", chain_id=config["chain_id"], token_address=config["token"], receiver_address=config["receiver"], amount_atomic=0, required_confirmations=config["min_confirmations"], created_block=created_block, last_checked_block=created_block, expires_at=now_utc() + timedelta(hours=24))
    db.add(order); db.flush()
    _, atomic = payment_amount_for_order(config["base_price"], order.id)
    order.amount_atomic = atomic
    db.commit(); db.refresh(order)
    return order


def _receipt_for_hash(config: dict, transaction_hash: str) -> dict | None:
    if not HASH_RE.match(transaction_hash or ""):
        return None
    return rpc_call(config, "eth_getTransactionReceipt", [transaction_hash])


def verify_order(db: Session, order: PaymentOrder) -> PaymentOrder:
    config = payment_config()
    if order.status == "CONFIRMED":
        return order
    if order.expires_at <= now_utc():
        order.status = "EXPIRED"; db.commit(); return order
    latest_block = polygon_block(config)
    if order.transaction_hash:
        receipt = _receipt_for_hash(config, order.transaction_hash)
        logs = receipt.get("logs", []) if receipt and str(receipt.get("status", "0x0")) == "0x1" else []
        if not any(matching_transfer(log, config, order.amount_atomic) for log in logs):
            order.status = "REJECTED"; db.commit(); return order
        block = int(str(receipt["blockNumber"]), 16)
        order.confirmations = max(0, latest_block - block + 1); order.confirmed_block = block
        order.status = "AWAITING_CONFIRMATIONS"
    else:
        from_block = max(order.created_block, order.last_checked_block)
        logs = rpc_call(config, "eth_getLogs", [{"fromBlock": hex(from_block), "toBlock": hex(latest_block), "address": config["token"], "topics": [TRANSFER_TOPIC, None, recipient_topic(config["receiver"])]}]) or []
        order.last_checked_block = latest_block
        for log in logs:
            if matching_transfer(log, config, order.amount_atomic):
                tx_hash = str(log.get("transactionHash", ""))
                claimed = db.scalar(select(PaymentOrder).where(PaymentOrder.transaction_hash == tx_hash, PaymentOrder.id != order.id))
                if claimed:
                    continue
                order.transaction_hash = tx_hash
                order.confirmed_block = int(str(log["blockNumber"]), 16)
                order.confirmations = max(0, latest_block - order.confirmed_block + 1)
                order.status = "AWAITING_CONFIRMATIONS"
                break
    if order.transaction_hash and order.confirmations >= order.required_confirmations:
        order.status = "CONFIRMED"; order.confirmed_at = now_utc(); order.premium_until = now_utc() + timedelta(days=config["premium_days"])
    db.commit(); db.refresh(order)
    return order


def verify_pending_orders(db: Session) -> int:
    count = 0
    for order in db.scalars(select(PaymentOrder).where(PaymentOrder.status.in_(["PENDING", "AWAITING_CONFIRMATIONS"]))).all():
        try:
            verify_order(db, order); count += 1
        except PaymentVerificationError:
            continue
    return count
