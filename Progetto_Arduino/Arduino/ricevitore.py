import json
import signal
import time
import uuid
from datetime import datetime
import paho.mqtt.client as mqtt

broker = "broker.hivemq.com"
port = 1883
topic = "arduino/distanza"

running = True
connected = False

def handle_signal(signum, frame):
    global running
    running = False
    print("\nTerminazione richiesta...")

signal.signal(signal.SIGINT, handle_signal)
signal.signal(signal.SIGTERM, handle_signal)

def on_connect(client, userdata, flags, reason_code, properties=None):
    global connected
    connected = True
    print(f"Connesso al broker ({reason_code}), in ascolto su '{topic}'")
    client.subscribe(topic, qos=1)

def on_disconnect(client, userdata, reason_code, properties=None):
    print(f"Disconnesso dal broker ({reason_code})")

def on_message(client, userdata, msg):
    payload = msg.payload.decode(errors="ignore")
    try:
        data = json.loads(payload)
        distanza = data.get("distance_cm")
        alarm = data.get("alarm")
        alarm_count = data.get("alarm_count")
        ts = data.get("timestamp_ms", int(time.time() * 1000))
        status = "⚠️ CRITICO" if alarm else "✅ OK"
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Distanza: {distanza} cm | Stato: {status} | Alarm Count: {alarm_count} | Timestamp: {ts}")
    except Exception:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Messaggio grezzo da {msg.topic}: {payload}")

client = mqtt.Client(client_id=f"receiver-{uuid.uuid4()}", protocol=mqtt.MQTTv5)
client.on_connect = on_connect
client.on_disconnect = on_disconnect
client.on_message = on_message

client.connect(broker, port, keepalive=60)
client.loop_start()

try:
    while running:
        time.sleep(0.5)
finally:
    running = False
    client.loop_stop()
    client.disconnect()
    print("Ricevitore terminato.")
