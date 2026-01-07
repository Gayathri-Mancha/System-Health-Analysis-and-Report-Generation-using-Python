import OpenOPC
import pywintypes

pywintypes.datetime = pywintypes.TimeType

opc = None

# Configuration for 25 valves
valve_ids = [
    'XV001', 'XV002', 'XV003', 'XV004', 'XV005', 'XV006', 'XV007', 'XV008', 'XV009', 'XV010', 'XV011',
    'XV012', 'XV013', 'XV014', 'XV015', 'XV016', 'XV018', 'XV024', 'XV030',
    'SV019', 'SV020', 'SV021', 'SV022', 'SV026', 'SV027'
]

VALVES = {}
for valve in valve_ids:
    VALVES[valve] = {
        'cmd': f'VM3_{valve}_DO_M_R3',
        'status_tags': {
            'r3_main': f'VM3_{valve}_R3_DI_M_ON',
            'r3_redt': f'VM3_{valve}_R3_DI_R_ON',
            'r4_main': f'VM3_{valve}_R4_DI_M_ON',
            'r4_redt': f'VM3_{valve}_R4_DI_R_ON',
            'valve_main': f'VM3_{valve}_R3_DI_SV_ON',
            'valve_redt': f'VM3_{valve}_R4_DI_SV_ON'
        },
        'response_on': f'VM3_{valve}_ON_TIME',
        'response_off': f'VM3_{valve}_OFF_TIME',
        'ignore_open': f'VM3_{valve}_DI_M_OPEN',
        'ignore_close': f'VM3_{valve}_DI_M_CLOSE'
    }

def connect_opc():
    global opc
    try:
        opc = OpenOPC.client()
        opc.connect('OPCServer.WinCC.1')
        return True, "✅ Connected to OPC server"
    except Exception as e:
        return False, f"❌ Connection failed: {e}"

def disconnect_opc():
    global opc
    try:
        opc.close()
        return True, "🔌 Disconnected from OPC server"
    except:
        return False, "⚠️ Disconnection failed"

def read_tag(tag):
    try:
        val, quality, timestamp = opc.read(tag)
        print(f"[DEBUG] {tag} => Value: {val}, Quality: {quality}, Timestamp: {timestamp}")
        return val
    except Exception as e:
        print(f"[ERROR] Failed reading {tag}: {e}")
        return "ERR"

def read_valve_feedback():
    global opc
    data = {}
    try:
        for valve in valve_ids:
            tags = VALVES[valve]['status_tags']
            values = {}

            # Process common tags for all valves (r3/r4 signals)
            for key, tag in tags.items():
                if key in ['valve_main', 'valve_redt'] and valve.startswith("SV"):
                    values[key] = "N/A"
                else:
                    try:
                        val, quality, _ = opc.read(tag)
                        values[key] = "OK" if quality == "Good" else "ERR"
                    except:
                        values[key] = "ERR"

            # For SV valves, response times are N/A
            if valve.startswith("SV"):
                values['response_on'] = "N/A"
                values['response_off'] = "N/A"
            else:
                try:
                    rt_on, quality_on, _ = opc.read(VALVES[valve]['response_on'])
                    values['response_on'] = rt_on if quality_on == "Good" else "ERR"
                except:
                    values['response_on'] = "ERR"
                try:
                    rt_off, quality_off, _ = opc.read(VALVES[valve]['response_off'])
                    values['response_off'] = rt_off if quality_off == "Good" else "ERR"
                except:
                    values['response_off'] = "ERR"

            data[valve] = values
        return True, data
    except:
        return False, {}

def send_command_to_valve(valve, state):
    global opc
    if valve not in VALVES:
        return False, f"❌ Valve {valve} not found"

    try:
        opc.write((VALVES[valve]['cmd'], state))
        return True, f"✅ Command {state} sent to {valve}"
    except Exception as e:
        return False, f"❌ Failed to send command: {e}"
