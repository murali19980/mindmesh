# e:\Mindmesh\mindmesh\agents\tax.py
"""
MindMesh Tax Compliance Agent (Phase 3)
Computes progressive income taxes and multi-national GST/VAT margins using high-precision Decimal.
"""

from decimal import Decimal, getcontext
from mindmesh.agents.base import BaseAgent
from mindmesh.core.mesh import MessageBus
from mindmesh.core.security import TokenAuthority

getcontext().prec = 28

class TaxAgent(BaseAgent):
    """
    Agent responsible for structural international tax deductions.
    Supports complex progressive marginal tier brackets matching formal regional profiles.
    """
    def __init__(self, agent_id: str, bus: MessageBus, token_authority: TokenAuthority):
        super().__init__(
            agent_id=agent_id,
            capabilities=["finance.tax"],
            bus=bus,
            token_authority=token_authority
        )

    async def process(self, message: dict) -> None:
        payload = message.get("payload", {})
        
        try:
            amount_raw = payload.get("amount", 0.0)
            region = payload.get("region", "").upper()
            vat_rate_raw = payload.get("vat_rate")

            amount = Decimal(str(amount_raw))
            if amount <= 0:
                await self.send_response(message, {
                    "status": "success", "tax_amount": 0.0, "effective_rate": 0.0, "net_amount": 0.0, "region": region
                })
                return

            calculated_tax = Decimal("0")

            if region == "IN":
                # Flat Indian Goods and Services Tax (GST) mapping
                calculated_tax = amount * Decimal("0.18")

            elif region == "US":
                # Progressive Federal Single Filer Bracket Structure (2024 Threshold Marks)
                brackets = [
                    (Decimal("11600"), Decimal("0.10")),
                    (Decimal("47150"), Decimal("0.12")),
                    (Decimal("100525"), Decimal("0.22")),
                    (Decimal("191950"), Decimal("0.24")),
                    (Decimal("243725"), Decimal("0.32")),
                    (Decimal("609350"), Decimal("0.35")),
                    (Decimal("1000000000000"), Decimal("0.37")) # Infinity ceiling cap
                ]
                
                previous_ceiling = Decimal("0")
                remaining_amount = amount
                
                for ceiling, rate in brackets:
                    if remaining_amount <= 0:
                        break
                    bracket_span = ceiling - previous_ceiling
                    taxable_chunk = min(remaining_amount, bracket_span)
                    calculated_tax += taxable_chunk * rate
                    remaining_amount -= taxable_chunk
                    previous_ceiling = ceiling

            elif region == "EU":
                # Flat European Value Added Tax (VAT) with dynamic custom rate override parameters
                rate_multiplier = Decimal(str(vat_rate_raw)) if vat_rate_raw is not None else Decimal("0.20")
                calculated_tax = amount * rate_multiplier

            elif region == "UK":
                # Progressive United Kingdom Income tax tiers
                uk_brackets = [
                    (Decimal("50270"), Decimal("0.20")),
                    (Decimal("1000000000000"), Decimal("0.40"))
                ]
                previous_ceiling = Decimal("0")
                remaining_amount = amount
                
                for ceiling, rate in uk_brackets:
                    if remaining_amount <= 0:
                        break
                    bracket_span = ceiling - previous_ceiling
                    taxable_chunk = min(remaining_amount, bracket_span)
                    calculated_tax += taxable_chunk * rate
                    remaining_amount -= taxable_chunk
                    previous_ceiling = ceiling
            else:
                await self.send_response(message, {"status": "error", "error": f"Unsupported region tracking code: '{region}'"})
                return

            # Safe conversion back to primitive floats for JSON payload transport layers
            tax_amount_val = float(round(calculated_tax, 2))
            effective_rate_val = float(round(calculated_tax / amount, 4))
            net_amount_val = float(round(amount - calculated_tax, 2))

            await self.send_response(message, {
                "status": "success",
                "tax_amount": tax_amount_val,
                "effective_rate": effective_rate_val,
                "net_amount": net_amount_val,
                "region": region
            })

        except Exception as e:
            await self.send_response(message, {"status": "error", "error": f"Tax compilation anomaly encountered: {str(e)}"})
