import OpenOPC
import pywintypes
import time

# Fix pywintypes error
pywintypes.datetime = pywintypes.TimeType

# Connect to WinCC OPC Server
opc = OpenOPC.client()

try:
    opc.connect('OPCServer.WinCC.1')  # Replace with actual server name
    print("✅ Connected to WinCC OPC Server")
except Exception as e:
    print(f"❌ Failed to connect: {e}")
    exit()

# Dictionary of 25 valve configurations from the report
VALVES = {}

# Valve tag names are dynamically generated based on the format
valve_ids = [
    'XV001', 'XV002', 'XV003', 'XV004', 'XV005', 'XV006', 'XV007', 'XV008', 'XV009', 'XV010', 'XV011',
    'XV024', 'XV030', 'XV012', 'XV013', 'XV014', 'XV015', 'XV016', 'XV018',
    'SV019', 'SV020', 'SV021', 'SV022', 'SV026', 'SV027'
]

for valve in valve_ids:
    VALVES[valve] = {
        'cmd': f'VM3_{valve}_DO_M_R3',
        'status_tags': {
            "R3_DI_M_ON": f'VM3_{valve}_R3_DI_M_ON',
            "R3_DI_R_ON": f'VM3_{valve}_R3_DI_R_ON',
            "R4_DI_M_ON": f'VM3_{valve}_R4_DI_M_ON',
            "R4_DI_R_ON": f'VM3_{valve}_R4_DI_R_ON',
            "R3_DI_SV_ON": f'VM3_{valve}_R3_DI_SV_ON',
            "R4_DI_SV_ON": f'VM3_{valve}_R4_DI_SV_ON'
        },
        'status_dynamic': {
            1: ('VALVE_OPEN', f'VM3_{valve}_DI_M_OPEN'),
            0: ('VALVE_CLOSE', f'VM3_{valve}_DI_M_CLOSE')
        },
        'response_time': {
            1: f'VM3_{valve}_ON_TIME',
            0: f'VM3_{valve}_OFF_TIME'
        }
    }

def operate_valve(valve_name, state):
    """Operate selected valve and read related tags."""
    if valve_name not in VALVES:
        print(f"❌ Valve {valve_name} not found.")
        return

    config = VALVES[valve_name]
    action = 'OPEN' if state == 1 else 'CLOSE'

    print(f"\n✍ Sending {action} command to {valve_name} (value: {state})")

    try:
        opc.write((config['cmd'], state))
        print(f"✅ Command sent to {config['cmd']}")
    except Exception as e:
        print(f"❌ Failed to send command: {e}")
        return

    time.sleep(1.5)  # Wait for tag updates

    print("\n🔍 Reading status feedbacks:")

    for name, tag in config['status_tags'].items():
        try:
            value, quality, _ = opc.read(tag)
            print(f"   {name}: {value} ({quality})")
        except Exception as e:
            print(f"   ❌ Failed to read {name} ({tag}): {e}")

    dynamic_name, dynamic_tag = config['status_dynamic'][state]
    try:
        value, quality, _ = opc.read(dynamic_tag)
        print(f"   {dynamic_name}: {value} ({quality})")
    except Exception as e:
        print(f"   ❌ Failed to read {dynamic_name} ({dynamic_tag}): {e}")

    response_tag = config['response_time'][state]
    try:
        response_time, quality, _ = opc.read(response_tag)
        print(f"\n⏱ Response Time ({action}): {response_time} seconds ({quality})")
    except Exception as e:
        print(f"❌ Failed to read response time tag: {e}")

# --- Command Input Loop ---
print("\n🔁 Multi-Valve Control Interface — Format: valve_name 1/0 or All 1/0 (q to quit)\n")

while True:
    user_input = input("Enter command (e.g. XV001 1, SV002 0, All 1): ").strip()

    if user_input.lower() == 'q':
        print("👋 Exiting control script.")
        break

    parts = user_input.split()
    if len(parts) != 2 or parts[1] not in ['0', '1']:
        print("⚠ Invalid format! Use: valve_name 1/0, All 1/0, or q")
        continue

    command = parts[0].upper()
    state = int(parts[1])

    if command == "ALL":
        for valve in VALVES:
            operate_valve(valve, state)
    else:
        operate_valve(command, state)

opc.close()
print("🔒 Disconnected from OPC Server")