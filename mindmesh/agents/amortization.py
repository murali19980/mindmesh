# e:\Mindmesh\mindmesh\agents\amortization.py
"""
MindMesh Amortization Engine Agent (Phase 3)
Calculates standard and step-up multi-phase amortization schedules with Decimal precision.
"""

from decimal import Decimal, getcontext
from mindmesh.agents.base import BaseAgent
from mindmesh.core.mesh import MessageBus
from mindmesh.core.security import TokenAuthority

# Establish 28-digit mathematical precision boundary
getcontext().prec = 28

class AmortizationAgent(BaseAgent):
    """
    Agent responsible for generating high-precision loan amortization timelines.
    Supports linear step-up interest rate restructuring mid-tenure.
    """
    def __init__(self, agent_id: str, bus: MessageBus, token_authority: TokenAuthority):
        super().__init__(
            agent_id=agent_id,
            capabilities=["finance.amortize"],
            bus=bus,
            token_authority=token_authority
        )

    async def process(self, message: dict) -> None:
        payload = message.get("payload", {})
        
        try:
            principal_raw = payload.get("principal")
            annual_rate_raw = payload.get("annual_rate")
            tenure_months_raw = payload.get("tenure_months")
            start_month = int(payload.get("start_month", 1))
            step_up_rate_raw = payload.get("step_up_rate")

            # Validate input limits
            if not principal_raw or not tenure_months_raw or int(tenure_months_raw) <= 0:
                await self.send_response(message, {"status": "error", "error": "Invalid principal value or zero tenure length input."})
                return

            P = Decimal(str(principal_raw))
            base_rate = Decimal(str(annual_rate_raw))
            n = Decimal(str(tenure_months_raw))
            
            if P <= 0:
                await self.send_response(message, {"status": "error", "error": "Principal constraint violation: Value must be greater than zero."})
                return

            full_schedule = []
            running_balance = P
            total_interest_paid = Decimal("0")
            
            # Step-Up Restructuring Flags Tracking
            is_step_up = start_month > 1 and step_up_rate_raw is not None
            
            # Calculate Base Parameters
            r_base = base_rate / Decimal("12")
            
            # Phase 1 Initial EMI Setup
            if r_base > 0:
                emi_1 = (P * r_base * ((Decimal("1") + r_base) ** n)) / (((Decimal("1") + r_base) ** n) - Decimal("1"))
            else:
                emi_1 = P / n
                
            current_emi = emi_1
            emi_phase1_val = emi_1
            emi_phase2_val = Decimal("0")

            # Iterate over the entire lifespan month by month
            for month in range(1, int(n) + 1):
                # Intercept execution if step-up point is triggered
                if is_step_up and month == start_month:
                    r_step = Decimal(str(step_up_rate_raw)) / Decimal("12")
                    remaining_months = n - Decimal(str(start_month)) + Decimal("1")
                    
                    if r_step > 0:
                        emi_2 = (running_balance * r_step * ((Decimal("1") + r_step) ** remaining_months)) / (((Decimal("1") + r_step) ** remaining_months) - Decimal("1"))
                    else:
                        emi_2 = running_balance / remaining_months
                        
                    current_emi = emi_2
                    emi_phase2_val = emi_2
                    r_base = r_step # Transition compounding rates to step values

                # Compute monthly slice allocations
                interest_slice = running_balance * r_base
                principal_slice = current_emi - interest_slice
                
                # Check for final month rounding adjustments
                if month == int(n) or running_balance < principal_slice:
                    principal_slice = running_balance
                    current_emi = principal_slice + interest_slice
                
                running_balance -= principal_slice
                total_interest_paid += interest_slice
                
                full_schedule.append({
                    "month": month,
                    "principal_paid": float(round(principal_slice, 2)),
                    "interest_paid": float(round(interest_slice, 2)),
                    "balance": float(round(max(Decimal("0"), running_balance), 2))
                })

            # Cap the array length payload block sizes to prevent network serialization bloat
            if len(full_schedule) <= 24:
                final_schedule = full_schedule
            else:
                final_schedule = full_schedule[:12] + full_schedule[-12:]

            # Downcast to standard float values to avoid JSON serialization failures
            response_payload = {
                "status": "success",
                "emi_phase1": float(round(emi_phase1_val, 2)),
                "emi_phase2": float(round(emi_phase2_val, 2)),
                "total_interest": float(round(total_interest_paid, 2)),
                "total_payment": float(round(P + total_interest_paid, 2)),
                "amortization_schedule": final_schedule
            }
            
            await self.send_response(message, response_payload)
            
        except Exception as e:
            await self.send_response(message, {"status": "error", "error": f"Amortization computation collapse: {str(e)}"})
