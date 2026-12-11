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
    cycles = max(50, min(int(data.get("cycles", 200)), 400))
    temp = float(data.get("temp", 82.0))
    vib = float(data.get("vibration", 4.5))
    alert_prob = float(data.get("alert_prob", 70.0))

    t = np.arange(1, cycles + 1)
    risk_base = -5.5 + 0.022 * t + 0.032 * (temp - 65.0) + 0.42 * (vib - 2.0)
    prob = 100.0 / (1.0 + np.exp(-risk_base))

    cur_prob = round(float(prob[-1]), 1)
    rul_cycles = max(0, int(np.sum(prob < alert_prob)))
    needs_maint = cur_prob >= alert_prob

    rng = np.random.default_rng(10)
    lat_4g = round(float(np.mean(rng.normal(42.0, 5.0, 200))), 2)
    lat_5g = round(float(np.mean(rng.normal(1.8, 0.3, 200))), 2)
    speedup = round(lat_4g / max(0.1, lat_5g), 1)

    story_steps = [
        f"1. 5G Telemetriya: Turbindən {temp:.0f}°C və {vib:.1f} mm/s vibrasiya {lat_5g} ms gecikmə ilə ötürüldü.",
        f"2. Rəqəmsal Əkiz: Virtual model {cycles} saatlıq iş rejimini real vaxtda sinxronlaşdırdı.",
        f"3. AIoT Proqnozu: Cari nasazlıq ehtimalı {cur_prob}% hesablandı (Hədd: {alert_prob:.0f}%).",
        f"4. Qərar: {'TƏCİLİ PLANLI TƏMİR! Qəza baş vermədən müdaxilə edin.' if needs_maint else f'Sistem sağlamdır — daha {rul_cycles} təhlükəsiz dövr qalıb.'}",
    ]

    return jsonify({
        "cycles": t.tolist(),
        "prob": [round(float(x), 2) for x in prob],
        "cur_prob": cur_prob,
        "alert_prob": alert_prob,
        "needs_maint": needs_maint,
        "rul_cycles": rul_cycles,
        "lat_4g": lat_4g,
        "lat_5g": lat_5g,
        "speedup": speedup,
        "story_steps": story_steps,
    })


@app.route("/api/export.csv", methods=["POST"])
def api_export():
    data = request.get_json(force=True) or {}
    cycles = max(50, min(int(data.get("cycles", 200)), 400))
    temp = float(data.get("temp", 82.0))
    vib = float(data.get("vibration", 4.5))
    t = np.arange(1, cycles + 1)
    risk_base = -5.5 + 0.022 * t + 0.032 * (temp - 65.0) + 0.42 * (vib - 2.0)
    prob = 100.0 / (1.0 + np.exp(-risk_base))

    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["Dovr", "Nasazliq_Ehtimali_%", "Status"])
    for c, p in zip(t, prob):
        w.writerow([int(c), round(float(p), 2), "TEXNIKI_XIDMET" if p >= 70 else "NORMAL"])
    return Response(
        out.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=digital_twin_aiot_hesabat.csv"},
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5003, debug=True)
