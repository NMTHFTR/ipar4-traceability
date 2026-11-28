from flask import Flask, jsonify, request
from flask_cors import CORS
from db import get_connection, init_db

app = Flask(__name__)
CORS(app)

EXPECTED_STATIONS = ["ST-01", "ST-02", "ST-03"]


@app.get("/api/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/api/events")
def get_events():
    lot_id = request.args.get("lot_id")
    product_id = request.args.get("product_id")

    query = "SELECT id, product_id, lot_id, station, status, timestamp FROM scan_events WHERE 1=1"
    params = []

    if lot_id:
        query += " AND lot_id = ?"
        params.append(lot_id)
    if product_id:
        query += " AND product_id = ?"
        params.append(product_id)

    query += " ORDER BY id DESC"

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()

    return jsonify([dict(r) for r in rows])


@app.get("/api/trace/<product_id>")
def trace_product(product_id: str):
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, product_id, lot_id, station, status, timestamp
            FROM scan_events
            WHERE product_id = ?
            ORDER BY id ASC
            """,
            (product_id,),
        ).fetchall()

    events = [dict(r) for r in rows]
    seen_stations = {e["station"] for e in events}
    missing_stations = [s for s in EXPECTED_STATIONS if s not in seen_stations]

    return jsonify(
        {
            "product_id": product_id,
            "events": events,
            "missing_stations": missing_stations,
            "has_missing_station": len(missing_stations) > 0,
        }
    )


@app.get("/api/faults")
def get_faults():
    with get_connection() as conn:
        fail_rows = conn.execute(
            """
            SELECT id, product_id, lot_id, station, status, timestamp
            FROM scan_events
            WHERE status != 'OK'
            ORDER BY id DESC
            """
        ).fetchall()

        all_rows = conn.execute(
            """
            SELECT product_id, lot_id, station
            FROM scan_events
            ORDER BY id ASC
            """
        ).fetchall()

    by_product = {}
    for r in all_rows:
        pid = r["product_id"]
        if pid not in by_product:
            by_product[pid] = {"lot_id": r["lot_id"], "stations": []}
        by_product[pid]["stations"].append(r["station"])

    skipped_items = []
    for pid, info in by_product.items():
        missing = [s for s in EXPECTED_STATIONS if s not in info["stations"]]
        if missing:
            skipped_items.append(
                {
                    "product_id": pid,
                    "lot_id": info["lot_id"],
                    "missing_stations": missing,
                }
            )

    fault_events = [dict(r) for r in fail_rows]
    faulty_lots = sorted({e["lot_id"] for e in fault_events})

    return jsonify(
        {
            "fault_events": fault_events,
            "faulty_lots": faulty_lots,
            "skipped_stations": skipped_items,
        }
    )


if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=True)