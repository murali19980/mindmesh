# mindmesh/core/mqtt_client.py
"""
MindMesh Native Asynchronous MQTT 3.1.1 Client Engine (Phase 10)
Handles packet framing, bitwise flags, and QoS 1 tracking loops over raw asyncio streams.
"""

import asyncio
import struct
import logging

logger = logging.getLogger("mindmesh.core.mqtt_client")

_broker_available = True

class MindMeshMQTTClient:
    def __init__(self, host: str, port: int = 1883, ssl_context=None):
        self.host = host
        self.port = port
        self.ssl_context = ssl_context
        self.reader = None
        self.writer = None
        self.next_packet_id = 1
        self._pending_qos1 = {}  # packet_id -> (topic, payload, retry_count, last_sent_time)
        self.connected = False
        self._loop_task = None
        self._incoming_queue = asyncio.Queue()

    async def connect(self, client_id: str) -> bool:
        """Establishes stream boundaries and executes the MQTT connection handshake."""
        global _broker_available
        if not _broker_available:
            return False

        try:
            self.reader, self.writer = await asyncio.open_connection(
                self.host, self.port, ssl=self.ssl_context
            )
            
            # Pack CONNECT fixed and variable header structures
            proto_name = b"\x00\x04MQTT"
            proto_level = b"\x04"
            connect_flags = b"\x02"  # Clean Session configuration flag
            keep_alive = b"\x00\x3c"  # 60 Second Keep-Alive window
            
            id_bytes = client_id.encode("utf-8")
            payload = struct.pack("!H", len(id_bytes)) + id_bytes
            variable_header = proto_name + proto_level + connect_flags + keep_alive
            
            remaining_len = len(variable_header) + len(payload)
            fixed_header = b"\x10" + self._encode_var_length(remaining_len)
            
            self.writer.write(fixed_header + variable_header + payload)
            await self.writer.drain()
            
            # Read and verify CONNACK frame
            connack_hdr = await self.reader.readexactly(2)
            if connack_hdr[0] != 0x20 or connack_hdr[1] != 2:
                raise ValueError("Malformed CONNACK packet header received.")
                
            connack_data = await self.reader.readexactly(2)
            if connack_data[1] != 0x00:
                raise ConnectionRefusedError(f"Broker refused handshake connection: {connack_data[1]}")
                
            self.connected = True
            self._loop_task = asyncio.create_task(self._packet_loop())
            return True
        except Exception as e:
            if _broker_available:
                logger.warning("Local loopback broker link unreachable: %s. Entering Silent Fallback Mode.", str(e))
                _broker_available = False
            self.connected = False
            return False

    def _encode_var_length(self, length: int) -> bytearray:
        encoded = bytearray()
        while True:
            encoded_byte = length % 128
            length //= 128
            if length > 0:
                encoded_byte |= 128
            encoded.append(encoded_byte)
            if length == 0:
                break
        return encoded

    async def _read_var_length(self) -> int:
        multiplier = 1
        value = 0
        while True:
            encoded_byte = (await self.reader.readexactly(1))[0]
            value += (encoded_byte & 127) * multiplier
            if (encoded_byte & 128) == 0:
                break
            multiplier *= 128
        return value

    async def subscribe(self, topic: str):
        """Dispatches an immutable SUBSCRIBE block across active network pipes."""
        if not self.connected:
            return
        packet_id = self.next_packet_id
        self.next_packet_id = (self.next_packet_id % 65535) + 1

        variable_header = struct.pack("!H", packet_id)
        topic_bytes = topic.encode("utf-8")
        payload = struct.pack("!H", len(topic_bytes)) + topic_bytes + b"\x00"  # Request QoS 0

        remaining = variable_header + payload
        fixed_header = b"\x82" + self._encode_var_length(len(remaining))
        self.writer.write(fixed_header + remaining)
        await self.writer.drain()

    async def publish(self, topic: str, payload_str: str, qos: int = 0):
        """Routes message frames, appending explicit packet trackers on QoS 1 configurations."""
        if not self.connected:
            return
        topic_bytes = topic.encode("utf-8")
        payload_bytes = payload_str.encode("utf-8")
        
        if qos == 0:
            variable_header = struct.pack("!H", len(topic_bytes)) + topic_bytes
            remaining = variable_header + payload_bytes
            fixed_header = b"\x30" + self._encode_var_length(len(remaining))
            self.writer.write(fixed_header + remaining)
            await self.writer.drain()
        else:
            packet_id = self.next_packet_id
            self.next_packet_id = (self.next_packet_id % 65535) + 1
            
            variable_header = struct.pack("!H", len(topic_bytes)) + topic_bytes + struct.pack("!H", packet_id)
            remaining = variable_header + payload_bytes
            fixed_header = b"\x32" + self._encode_var_length(len(remaining))  # Fixed publish flag byte with QoS 1 bit set
            
            self._pending_qos1[packet_id] = (topic, payload_str, 0, asyncio.get_event_loop().time())
            self.writer.write(fixed_header + remaining)
            await self.writer.drain()

    async def _send_puback(self, packet_id: int):
        packet_data = struct.pack("!H", packet_id)
        self.writer.write(b"\x40\x02" + packet_data)
        await self.writer.drain()

    async def _packet_loop(self):
        retry_task = asyncio.create_task(self._qos1_retry_loop())
        try:
            while self.connected:
                header_byte = (await self.reader.readexactly(1))[0]
                packet_type = header_byte >> 4
                flags = header_byte & 0x0F

                rem_len = await self._read_var_length()
                packet_data = await self.reader.readexactly(rem_len)

                if packet_type == 3:  # Incoming PUBLISH packet stream match
                    topic_len = struct.unpack("!H", packet_data[0:2])[0]
                    topic = packet_data[2:2+topic_len].decode("utf-8")
                    idx = 2 + topic_len

                    qos_flag = (flags >> 1) & 0x03
                    if qos_flag == 1:
                        p_id = struct.unpack("!H", packet_data[idx:idx+2])[0]
                        idx += 2
                        await self._send_puback(p_id)

                    payload_str = packet_data[idx:].decode("utf-8")
                    await self._incoming_queue.put((topic, payload_str))

                elif packet_type == 4:  # Incoming PUBACK confirmation parsing
                    p_id = struct.unpack("!H", packet_data[0:2])[0]
                    if p_id in self._pending_qos1:
                        del self._pending_qos1[p_id]
                        
                elif packet_type == 13:  # PINGRESP heartbeats
                    pass
        except (asyncio.IncompleteReadError, ConnectionError):
            pass
        finally:
            self.connected = False
            retry_task.cancel()

    async def _qos1_retry_loop(self):
        try:
            while self.connected:
                await asyncio.sleep(2.0)
                now = asyncio.get_event_loop().time()
                for packet_id, (topic, payload_str, retries, t_stamp) in list(self._pending_qos1.items()):
                    if now - t_stamp >= 2.0:
                        if retries >= 3:
                            del self._pending_qos1[packet_id]
                            continue
                        if not self.connected:
                            break
                        
                        topic_bytes = topic.encode("utf-8")
                        payload_bytes = payload_str.encode("utf-8")
                        variable_header = struct.pack("!H", len(topic_bytes)) + topic_bytes + struct.pack("!H", packet_id)
                        remaining = variable_header + payload_bytes
                        fixed_header = b"\x32" + self._encode_var_length(len(remaining))
                        
                        self.writer.write(fixed_header + remaining)
                        await self.writer.drain()
                        self._pending_qos1[packet_id] = (topic, payload_str, retries + 1, now)
        except asyncio.CancelledError:
            pass

    async def message_stream(self):
        """Async generator rendering clean unpacked incoming data packets strings natively."""
        while True:
            yield await self._incoming_queue.get()

    async def disconnect(self):
        self.connected = False
        if self._loop_task:
            self._loop_task.cancel()
        if self.writer:
            try:
                self.writer.write(b"\xe0\x00")  # DISCONNECT control packet
                await self.writer.drain()
                self.writer.close()
                await self.writer.wait_closed()
            except Exception:
                pass
