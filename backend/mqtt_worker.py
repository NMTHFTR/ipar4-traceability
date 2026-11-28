import json
import paho.mqtt.client as mqtt
from db import get_connection, init_db

BROKER = "broker.hivemq.com"
PORT = 1883
TOPIC = "ipar4/traceability/scans"

REQUIRED_FIELDS = {"product_id", "lot_id", "station", "status", "timestamp"}


def save_event(event: dict) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO scan_events (product_id, lot_id, station, status, timestamp)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                str(event["product_id"]),
                str(event["lot_id"]),
                str(event["station"]),
                str(event["status"]),
                str(event["timestamp"]),
            ),
        )
        conn.commit()


def on_connect(client, userdata, flags, reason_code, properties=None):
    if reason_code == 0 or getattr(reason_code, "is_failure", False) is False:
        print(f"[MQTT] Csatlakozva ({BROKER}:{PORT}), feliratkozás: {TOPIC}")
        client.subscribe(TOPIC, qos=1)
    else:
        print(f"[MQTT] Csatlakozási hiba: {reason_code}")


def on_message(client, userdata, msg):
    try:
        raw = msg.payload.decode("utf-8")
        data = json.loads(raw)

        if not isinstance(data, dict) or not REQUIRED_FIELDS.issubset(data.keys()):
            print(f"[WARN] Hiányos vagy hibás struktúrájú üzenet: {raw}")
            return

        save_event(data)
        print(
            f"[DB] Mentve -> product={data['product_id']} | lot={data['lot_id']} "
            f"| station={data['station']} | status={data['status']}"
        )
    except json.JSONDecodeError:
        print(f"[WARN] Nem érvényes JSON: {msg.payload!r}")
    except Exception as exc:
        print(f"[ERR] Feldolgozási hiba: {exc}")


def run_worker() -> None:
    init_db()
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message

    client.connect(BROKER, PORT, keepalive=60)
    print("[MQTT] Worker elindult, várakozás üzenetekre (Ctrl+C a leállításhoz)...")
    try:
        client.loop_forever()
    except KeyboardInterrupt:
        print("\n[MQTT] Worker leállítva.")
    finally:
        client.disconnect()


if __name__ == "__main__":
    run_worker()