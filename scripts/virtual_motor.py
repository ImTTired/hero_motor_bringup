#!/usr/bin/env python3

import math
import socket
import struct
import time

# Virtual testing only: never bind to a physical CAN bus.
CAN_INTERFACE = "vcan0"

COMMAND_ID = 0x200
FEEDBACK_ID = 0x201

CAN_FRAME = struct.Struct("=IB3x8s")

# Simplified motor model.
KT = 0.0156223893
J = 0.0002
B = 0.0001

MAX_CURRENT = 20.0
MAX_RAW = 16384
ENCODER_COUNTS = 8192

DT = 0.002
COMMAND_TIMEOUT = 0.1

sock = socket.socket(
    socket.AF_CAN,
    socket.SOCK_RAW,
    socket.CAN_RAW
)

sock.bind((CAN_INTERFACE,))
sock.setblocking(False)

omega = 0.0
theta = 0.0
current = 0.0

last_command = time.monotonic()
next_tick = time.monotonic()

print("Virtual M3508 started on vcan0")
print("Command ID: 0x200")
print("Feedback ID: 0x201")
print("Press Ctrl+C to stop.")

try:
    while True:

        # 1. Receive simulated C620 current commands.
        for _ in range(100):
            try:
                frame = sock.recv(CAN_FRAME.size)
            except BlockingIOError:
                break

            if len(frame) != CAN_FRAME.size:
                continue

            can_id, dlc, data = CAN_FRAME.unpack(frame)

            if can_id == COMMAND_ID and dlc == 8:
                raw_command = struct.unpack(">h", data[:2])[0]

                raw_command = max(
                    -MAX_RAW, min(MAX_RAW, raw_command)
                )

                current = raw_command * MAX_CURRENT / MAX_RAW
                last_command = time.monotonic()

        # 2. Stop applying current after command timeout.
        if time.monotonic() - last_command > COMMAND_TIMEOUT:
            current = 0.0

        # 3. Simulate motor dynamics.
        torque = KT * current
        acceleration = (torque - B * omega) / J

        omega += acceleration * DT
        theta += omega * DT

        # 4. Convert physical values to C620 feedback fields.
        encoder = int(
            (theta % (2.0 * math.pi))
            / (2.0 * math.pi)
            * ENCODER_COUNTS
        )

        rpm = int(omega * 60.0 / (2.0 * math.pi))
        rpm = max(-32768, min(32767, rpm))

        current_raw = int(current * MAX_RAW / MAX_CURRENT)

        temperature = 30

        payload = struct.pack(
            ">HhhBB",
            encoder,
            rpm,
            current_raw,
            temperature,
            0
        )

        # 5. Send feedback.
        feedback_frame = CAN_FRAME.pack(
            FEEDBACK_ID,
            8,
            payload
        )

        sock.send(feedback_frame)

        # 6. Maintain approximately 500 Hz feedback.
        next_tick += DT
        delay = next_tick - time.monotonic()

        if delay > 0:
            time.sleep(delay)
        else:
            next_tick = time.monotonic()

except KeyboardInterrupt:
    print("\nVirtual motor stopped.")

finally:
    sock.close()
