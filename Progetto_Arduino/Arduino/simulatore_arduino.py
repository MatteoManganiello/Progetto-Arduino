import json
import random
import signal
import sys
import time
import uuid
import paho.mqtt.client as mqtt

broker = "broker.hivemq.com"
port = 8000
topic = "arduino/distanza"
threshold_cm = 20
negative_buzzer_after = 9
negative_buzzer_seconds = 10
publish_interval_s = 2

running = True
connected = False
alarm_count = 0

def handle_signal(signum, frame):
    global running
    running = False

signal.signal(signal.SIGINT, handle_signal)
signal.signal(signal.SIGTERM, handle_signal)

def on_connect(client, userdata, flags, reason_code, properties=None):
    global connected
    connected = True
    print(f"Connesso al broker ({reason_code})")

def on_disconnect(client, userdata, reason_code, properties=None):
    print(f"Disconnesso dal broker ({reason_code})")

def on_publish(client, userdata, mid):
    pass

client = mqtt.Client(client_id=f"sim-{uuid.uuid4()}", transport="websockets", protocol=mqtt.MQTTv5)
client.on_connect = on_connect
client.on_disconnect = on_disconnect
client.on_publish = on_publish

client.connect(broker, port, keepalive=60)
client.loop_start()

t0 = time.time()
while not connected:
    if time.time() - t0 > 5:
        print("Connessione in ritardo, riprovo...")
        t0 = time.time()
        try:
            client.reconnect()
        except Exception as e:
            print(f"Errore di riconnessione: {e}")
    time.sleep(0.1)

try:
    while running:
        distanza = random.randint(5, 100)
        print(f"[SIMULAZIONE] Distanza rilevata: {distanza} cm")

        if distanza < threshold_cm:
            alarm_count += 1
            print(" Buzzer ATTIVO (distanza critica)")
            if alarm_count == negative_buzzer_after:
                print(f" Buzzer NEGATIVO ATTIVO per {negative_buzzer_seconds} secondi!")
                start = time.time()
                for i in range(negative_buzzer_seconds):
                    print(f" Secondi trascorsi: {i + 1}")
                    time.sleep(1)
                print(" Buzzer NEGATIVO SPENTO")
                alarm_count = 0
        else:
            print(" Distanza sicura - buzzer spento")
            alarm_count = 0

        payload = {
            "distance_cm": distanza,
            "timestamp_ms": int(time.time() * 1000),
            "alarm": distanza < threshold_cm,
            "alarm_count": alarm_count
        }

        info = client.publish(topic, json.dumps(payload), qos=1, retain=False)
        info.wait_for_publish(timeout=3)
        print(f" Pubblicato su MQTT: {payload}\n")

        time.sleep(publish_interval_s)
finally:
    running = False
    client.loop_stop()
    client.disconnect()
    print("Terminato.")
