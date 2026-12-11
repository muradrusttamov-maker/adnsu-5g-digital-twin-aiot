import csv
import io
import os
import numpy as np
from flask import Flask, jsonify, render_template, request, Response

BASE_APP_DIR = os.path.dirname(os.path.abspath(__file__))
TPL_DIR = os.path.join(BASE_APP_DIR, "templates") if os.path.isdir(os.path.join(BASE_APP_DIR, "templates")) else BASE_APP_DIR
app = Flask(__name__, template_folder=TPL_DIR)


@app.route("/health")
def health():
    return jsonify({"status": "ok", "service": "5g-digital-twin-aiot"})


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/twin", methods=["POST"])
def api_twin():
    data = request.get_json(force=True) or {}
    cycle = max(1, min(int(data.get("cycles", 160)), 500))
    temp = float(data.get("temp", 76.0))
    vib = float(data.get("vibration", 3.2))
    alert_prob = float(data.get("alert_prob", 70.0))

    risk_val = -5.4 + 0.020 * cycle + 0.035 * (temp - 65.0) + 0.45 * (vib - 2.0)
    cur_prob = round(float(100.0 / (1.0 + np.exp(-risk_val))), 1)
    needs_maint = cur_prob >= alert_prob

    rng = np.random.default_rng(cycle)
    lat_5g = round(float(max(1.1, rng.normal(1.8, 0.25))), 2)
    lat_4g = round(float(max(28.0, rng.normal(42.0, 4.5))), 2)
    rul_cycles = max(0, int((alert_prob / 100.0 * 220) - cycle * 0.7)) if not needs_maint else 0

    story_steps = [
        f"1. 5G Telemetriya: Dövr #{cycle} — {temp:.1f}°C və {vib:.2f} mm/s siqnalı {lat_5g} ms-də gəldi.",
        f"2. Rəqəmsal Əkiz: Turbin rotoru {3200 + int(vib * 80)} RPM sürətlə virtual modeldə fırlanır.",
        f"3. AIoT Proqnoz: Cari nasazlıq ehtimalı {cur_prob}% (Hədd: {alert_prob:.0f}%).",
        f"4. Qərar: {'KRİTİK! Qəza riski — Soyutma və ya Təmirə keçin!' if needs_maint else f'Normal iş rejimi ({rul_cycles} təhlükəsiz dövr qalıb).'}",
    ]

    return jsonify({
        "cycle": cycle,
        "temp": round(temp, 1),
        "vibration": round(vib, 2),
        "cur_prob": cur_prob,
        "needs_maint": needs_maint,
        "rul_cycles": rul_cycles,
        "lat_5g": lat_5g,
        "lat_4g": lat_4g,
        "speedup": round(lat_4g / max(0.1, lat_5g), 1),
        "story_steps": story_steps,
    })


@app.route("/api/export.csv", methods=["POST"])
def api_export():
    data = request.get_json(force=True) or {}
    history = data.get("history", [])
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["Dovr", "Temperatur_C", "Vibrasiya_mms", "Nasazliq_Ehtimali_%", "5G_ms", "Status"])
    if history:
        for row in history:
            p = float(row.get("prob", 0))
            w.writerow([
                row.get("cycle", 0),
                row.get("temp", 0),
                row.get("vib", 0),
                p,
                row.get("lat5g", 1.8),
                "TEXNIKI_XIDMET" if p >= 70 else "NORMAL",
            ])
    else:
        for c in range(1, 21):
            w.writerow([c, 70 + c * 0.6, 2.5 + c * 0.1, round(15 + c * 2.5, 1), 1.8, "NORMAL"])
    return Response(
        out.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=digital_twin_simulasiya_jurnal.csv"},
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5003, debug=True)
