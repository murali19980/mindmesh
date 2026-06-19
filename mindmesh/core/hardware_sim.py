# mindmesh/core/hardware_sim.py
"""
MindMesh In-Process Edge Infrastructure Simulation Engine (Phase 10)
Connects to the local network port to simulate floating battery reserves and flow variances.
"""

import asyncio
import json
import random
import logging
from mindmesh.core.mqtt_client import MindMeshMQTTClient

logger = logging.getLogger("mindmesh.core.hardware_sim")

class HardwareSimulator:
    def __init__(self, host: str = "127.0.0.1", port: int = 1883):
        self.host = host
        self.port = port
        self.client = MindMeshMQTTClient(host=host, port=port)
        self.running = False
        self.battery_base = 100.0
        self.flow_base = 2.5

    async def run(self):
        self.running = True
        connected = await self.client.connect(client_id="mindmesh_hardware_simulator")
        if not connected:
            logger.warning("Hardware simulator failed to allocate loopback network broker connection socket.")
            return

        try:
            while self.running and self.client.connected:
                # Randomly execute a 4.0-second silent blackout state to evaluate system timeouts
                if random.random() < 0.10:
                    logger.info("Simulator executing 4.0-second silent blackout phase to check breakers...")
                    await asyncio.sleep(4.0)
                    if not self.running or not self.client.connected:
                        break

                self.battery_base += random.choice([-0.1, 0.1])
                self.battery_base = max(0.0, min(150.0, self.battery_base))
                
                solar_data = {
                    "storage_kwh": round(self.battery_base, 2),
                    "generation_kw": round(random.uniform(0.0, 10.0), 2),
                    "load_kw": round(random.uniform(1.0, 5.0), 2),
                    "shedding": random.choice([True, False])
                }
                await self.client.publish("estate/solar/telemetry", json.dumps(solar_data), qos=0)

                noise = random.uniform(-0.5, 0.5)
                hydro_data = {
                    "flow_rate": round(self.flow_base + noise, 2),
                    "valves": {"primary": "open", "secondary": "closed"},
                    "active_valve": "primary"
                }
                await self.client.publish("estate/hydro/telemetry", json.dumps(hydro_data), qos=0)

                await asyncio.sleep(0.5)
        except asyncio.CancelledError:
            pass
        finally:
            await self.client.disconnect()

    def stop(self):
        self.running = False
