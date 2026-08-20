"""Monitor determinístico local; não detém chaves nem inicia transações."""
import asyncio
from sqlalchemy.orm import Session
from ..database import engine
from .premium import verify_pending_orders

async def monitor_pending_payments(stop_event: asyncio.Event, interval_seconds: int = 90):
    while not stop_event.is_set():
        try:
            with Session(engine) as db:
                await asyncio.to_thread(verify_pending_orders, db)
        except Exception:
            # Falhas de RPC não expõem dados e serão mostradas quando o pedido for consultado novamente.
            pass
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval_seconds)
        except asyncio.TimeoutError:
            continue
