import subprocess
import random
import platform
import sqlite3
import psutil
import datetime
import requests
from flask import Flask, render_template, request, jsonify, session, redirect, url_for

# ─── App Config ───────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = "agrichatops_ultra_secret_2026"

WEATHER_API_KEY = "bd5e378503939ddaee76f12ad7a97608"  # Free OpenWeather API
CITY = "Bengaluru"  # Change to your city

# ─── AI Risk Prediction ───────────────────────────────────────
def predict_crop_risk(soil_moisture, temperature):
    """AI model to predict crop failure risk based on soil and temperature."""
    risk = (soil_moisture * 0.5) + (temperature * 0.5)
    return round(min(risk, 99), 1)

# ─── Simulated IoT Sensor Data ────────────────────────────────
def get_sensor_data():
    """Simulates IoT farm sensors: soil moisture, temperature, humidity."""
    return {
        "soil_moisture": round(random.uniform(20, 90), 1),
        "temperature":   round(random.uniform(18, 45), 1),
        "humidity":      round(random.uniform(30, 90), 1),
        "water_flow":    round(random.uniform(5, 50), 1),
        "fertilizer":    round(random.uniform(2, 20), 1),
    }

# ─── Database ─────────────────────────────────────────────────
def init_db():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY, username TEXT, password TEXT)''')
    c.execute("SELECT * FROM users")
    if not c.fetchone():
        c.execute("INSERT INTO users (username, password) VALUES ('admin', 'agri2026')")
    conn.commit()
    conn.close()

init_db()

# ─── Auth ─────────────────────────────────────────────────────
@app.before_request
def require_login():
    allowed = ['login', 'static']
    if 'logged_in' not in session and request.endpoint not in allowed:
        return redirect(url_for('login'))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        data = request.json
        conn = sqlite3.connect('users.db')
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?",
                  (data.get("username"), data.get("password")))
        user = c.fetchone()
        conn.close()
        if user:
            session["logged_in"] = True
            return jsonify({"status": "success"})
        return jsonify({"status": "error"}), 401
    return render_template("login.html")

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for('login'))

# ─── Farm Commands ────────────────────────────────────────────
@app.route("/execute", methods=["POST"])
def execute():
    cmd_raw = request.json.get("command", "").strip()
    sensors = get_sensor_data()

    if cmd_raw == "/farm-status":
        res = (f"🌾 FARM STATUS REPORT\n"
               f"   Soil Moisture : {sensors['soil_moisture']}%\n"
               f"   Temperature   : {sensors['temperature']}°C\n"
               f"   Humidity      : {sensors['humidity']}%\n"
               f"   Water Flow    : {sensors['water_flow']} L/min\n"
               f"   Fertilizer    : {sensors['fertilizer']} kg/hr\n"
               f"   Status        : All zones operational ✅")

    elif cmd_raw == "/irrigate":
        res = f"💧 Irrigation triggered → Zone A activated | Water flow: {sensors['water_flow']} L/min | ETA: 30 mins"

    elif cmd_raw == "/stop-irrigation":
        res = "🛑 Irrigation stopped → All zones closed | Water saved: 120L"

    elif cmd_raw == "/activate-pumps":
        res = f"⚡ Water pumps scaled → 2 → 5 pumps active | Flow rate: {sensors['water_flow']} L/min | Load balanced"

    elif cmd_raw == "/pest-risk":
        risk = predict_crop_risk(sensors['soil_moisture'], sensors['temperature'])
        status = "🔴 CRITICAL - Spray pesticide now!" if risk > 70 else "🟡 WARNING - Monitor closely" if risk > 40 else "🟢 STABLE - No pest threat"
        res = f"🐛 PEST RISK ANALYSIS\n   Risk Score : {risk}%\n   Status     : {status}"

    elif cmd_raw == "/soil-report":
        moisture = sensors['soil_moisture']
        condition = "DRY - Irrigation needed" if moisture < 40 else "OPTIMAL" if moisture < 70 else "WET - Reduce water"
        res = (f"🌱 SOIL HEALTH REPORT\n"
               f"   Moisture  : {moisture}% → {condition}\n"
               f"   Temp      : {sensors['temperature']}°C\n"
               f"   Humidity  : {sensors['humidity']}%")

    elif cmd_raw == "/harvest-ready":
        temp = sensors['temperature']
        moisture = sensors['soil_moisture']
        ready = temp >= 25 and 40 <= moisture <= 65
        res = (f"🌽 HARVEST READINESS CHECK\n"
               f"   Temperature : {temp}°C\n"
               f"   Soil        : {moisture}%\n"
               f"   Result      : {'✅ READY TO HARVEST!' if ready else '⏳ Not ready yet - wait 3-5 days'}")

    elif cmd_raw == "/weather-alert":
        try:
            url = f"http://api.openweathermap.org/data/2.5/weather?q={CITY}&appid={WEATHER_API_KEY}&units=metric"
            r = requests.get(url, timeout=5)
            w = r.json()
            desc = w['weather'][0]['description'].title()
            temp = w['main']['temp']
            humidity = w['main']['humidity']
            res = (f"🌦️ WEATHER REPORT — {CITY}\n"
                   f"   Condition : {desc}\n"
                   f"   Temp      : {temp}°C\n"
                   f"   Humidity  : {humidity}%\n"
                   f"   Advisory  : {'💧 Reduce irrigation today' if humidity > 70 else '🚿 Irrigation recommended'}")
        except:
            res = "⚠️ Weather service unavailable. Using sensor data instead."

    elif cmd_raw == "/emergency-stop":
        res = "🚨 EMERGENCY STOP ACTIVATED → All pumps off | All valves closed | Alert sent to farmer"

    elif cmd_raw == "/carbon-saved":
        water_saved = random.randint(200, 800)
        power_saved = round(random.uniform(2, 10), 1)
        res = (f"♻️ SUSTAINABILITY REPORT\n"
               f"   Water saved today : {water_saved} Litres\n"
               f"   Power saved       : {power_saved} kWh\n"
               f"   Carbon offset     : {round(power_saved * 0.82, 2)} kg CO₂")

    elif cmd_raw == "/check-health":
        res = "✅ AgriChatOps: All farm systems operational | Sensors: Online | Pumps: Ready"

    elif cmd_raw == "/system-info":
        try:
            cpu = psutil.cpu_percent(interval=1)
            ram = psutil.virtual_memory()
            boot = datetime.datetime.fromtimestamp(psutil.boot_time()).strftime("%Y-%m-%d %H:%M:%S")
            res = (f"🖥️ SYSTEM INFO\n"
                   f"   OS       : {platform.system()} {platform.release()}\n"
                   f"   CPU      : {cpu}%\n"
                   f"   RAM      : {ram.percent}% ({round(ram.used/(1024**3),2)} GB used)\n"
                   f"   Boot     : {boot}")
        except Exception as e:
            res = f"System info error: {str(e)}"

    elif cmd_raw == "/help":
        res = ("📋 AgriChatOps Commands:\n"
               "   /farm-status      → Full farm health report\n"
               "   /irrigate         → Start irrigation\n"
               "   /stop-irrigation  → Stop all irrigation\n"
               "   /activate-pumps   → Scale water pumps\n"
               "   /pest-risk        → AI pest attack prediction\n"
               "   /soil-report      → Soil health analysis\n"
               "   /harvest-ready    → Check crop harvest status\n"
               "   /weather-alert    → Live weather + advisory\n"
               "   /emergency-stop   → Stop ALL farm systems\n"
               "   /carbon-saved     → Sustainability report\n"
               "   /check-health     → System health check\n"
               "   /system-info      → Server info")
    else:
        res = f"❌ Unknown command: '{cmd_raw}' — Type /help to see all commands."

    return jsonify({"response": res})

# ─── Stats API ────────────────────────────────────────────────
@app.route("/stats")
def stats():
    sensors = get_sensor_data()
    cpu = psutil.cpu_percent(interval=0.5)
    ram = psutil.virtual_memory().percent
    moisture_status = "OPTIMAL" if 40 <= sensors['soil_moisture'] <= 70 else "CHECK NEEDED"
    return jsonify({
        "latency":     f"{sensors['soil_moisture']}%",   # Soil Moisture
        "deployments": f"{sensors['temperature']}°C",    # Temperature
        "errors":      moisture_status,                   # Soil Status
        "cpu":         cpu,
        "ram":         ram,
        "humidity":    sensors['humidity'],
        "water_flow":  sensors['water_flow'],
        "fertilizer":  sensors['fertilizer'],
    })

# ─── AI Crop Risk Prediction API ─────────────────────────────
@app.route('/predict')
def predict():
    sensors = get_sensor_data()
    risk = predict_crop_risk(sensors['soil_moisture'], sensors['temperature'])
    status = "CRITICAL" if risk > 70 else "WARNING" if risk > 40 else "STABLE"
    return jsonify({
        "risk":     risk,
        "status":   status,
        "cpu":      sensors['soil_moisture'],   # Reused for soil bar
        "ram":      sensors['humidity'],         # Reused for humidity bar
        "temp":     sensors['temperature'],
        "sensors":  sensors
    })

# ─── Profile Update ──────────────────────────────────────────
@app.route("/update-profile", methods=["POST"])
def update_profile():
    data = request.json
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute("UPDATE users SET username=?, password=? WHERE id=1",
              (data.get("username"), data.get("password")))
    conn.commit()
    conn.close()
    return jsonify({"status": "success"})

# ─── Run ─────────────────────────────────────────────────────
if __name__ == "__main__":
    app.run(debug=True)