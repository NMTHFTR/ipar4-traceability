import json
import random
import time
from datetime import datetime, timezone
import paho.mqtt.client as mqtt

BROKER = "broker.hivemq.com"
PORT = 1883
TOPIC = "ipar4/traceability/scans"

STATIONS = ["ST-01", "ST-02", "ST-03"]


def build_event(product_id: str, lot_id: str, station: str, status: str = "OK") -> dict:
    return {
        "product_id": product_id,
        "lot_id": lot_id,
        "station": station,
        "status": status,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def simulate_production(num_products: int = 5, delay_sec: float = 0.5, inject_faults: bool = True):
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.connect(BROKER, PORT, keepalive=60)
    client.loop_start()

    faulty_lot = "LOT-2026-002"

    try:
        for i in range(1, num_products + 1):
            product_id = f"PRD-{i:04d}"
            lot_id = f"LOT-2026-{(i % 3) + 1:03d}"

            for idx, station in enumerate(STATIONS):
                # Hiba-injektálás teszteléshez: egy adott sarzsnál néha FAIL, vagy egy darabnál kimarad ST-02
                if inject_faults and i == 3 and station == "ST-02":
                    print(f"[SIM] Kihagyott állomás szimulálva: {product_id} @ {station}")
                    continue

                status = "OK"
                if inject_faults and lot_id == faulty_lot and station == "ST-03" and random.random() < 0.5:
                    status = "FAIL"

                payload = build_event(product_id, lot_id, station, status)
                client.publish(TOPIC, json.dumps(payload), qos=1)
                print(f"[PUB] {payload}")
                time.sleep(delay_sec)
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    simulate_production(num_products=6, delay_sec=0.3, inject_faults=True)