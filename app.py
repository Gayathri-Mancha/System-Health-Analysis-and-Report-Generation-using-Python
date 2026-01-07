from flask import Flask, render_template, redirect, url_for, send_file, request, flash
from opc_helper import connect_opc, disconnect_opc, read_valve_feedback, send_command_to_valve
import datetime
import pdfkit
from flask import send_file

app = Flask(__name__)
app.secret_key = "valve-readiness-secret-key"

valves = [
    {"tag": "XV001", "location": "Service Room", "purpose": "Inlet Valve to Hot Water Storage Tank"},
    {"tag": "XV002", "location": "Service Room", "purpose": "Inlet Valve to Cold Water Storage Tank"},
    {"tag": "XV003", "location": "Service Room", "purpose": "Outlet Valve to Cold Water Storage Tank"},
    {"tag": "XV004", "location": "Service Room", "purpose": "Inlet Selection b/w Cold water pump and Standby water pump"},
    {"tag": "XV005", "location": "Service Room", "purpose": "Inlet Selection b/w Hot water pump and Standby water pump"},
    {"tag": "XV006", "location": "Service Room", "purpose": "Outlet Selection b/w Cold and Standby water pump"},
    {"tag": "XV007", "location": "Service Room", "purpose": "Outlet Selection b/w Hot and Standby water pump"},
    {"tag": "XV008", "location": "Service Room", "purpose": "Plate Heat Exchanger Selection Valve"},
    {"tag": "XV009", "location": "Service Room", "purpose": "Inlet Valve to Bowl Jacket"},
    {"tag": "XV010", "location": "Service Room", "purpose": "Outlet Valve to Bowl Jacket"},
    {"tag": "XV011", "location": "Service Room", "purpose": "Tank Internal Circulation"},
    {"tag": "XV024", "location": "Service Room", "purpose": "Outlet Valve to Hot Water Storage Tank"},
    {"tag": "XV030", "location": "Service Room", "purpose": "Selection Valve to Bypass Bowl Jacket"},
    {"tag": "XV012", "location": "Feeder Room", "purpose": "TDI Batching Valve"},
    {"tag": "XV013", "location": "Feeder Room", "purpose": "HTPB Feeding Valve"},
    {"tag": "XV014", "location": "Feeder Room", "purpose": "AP Feeding Valve"},
    {"tag": "XV015", "location": "Feeder Room", "purpose": "AL Feeding Valve"},
    {"tag": "XV016", "location": "Feeder Room", "purpose": "TDI Metering ON/OFF Valve"},
    {"tag": "XV018", "location": "Feeder Room", "purpose": "TDI Feeding Valve"},
    {"tag": "SV019", "location": "Feeder Room", "purpose": "AP Bin Vibrator Valve"},
    {"tag": "SV020", "location": "Feeder Room", "purpose": "AL Bin Vibrator Valve"},
    {"tag": "SV021", "location": "Feeder Room", "purpose": "AL Line Vibrator Valve"},
    {"tag": "SV022", "location": "Feeder Room", "purpose": "AP Line Vibrator Valve"},
    {"tag": "SV026", "location": "Feeder Room", "purpose": "TDI Bin Vibrator Valve"},
    {"tag": "SV027", "location": "Feeder Room", "purpose": "AL Bin Vibrator Valve"}
]

connected = False
live_data = {}

@app.route("/")
def index():
    return render_template("report.html", valves=valves, connected=connected, data=live_data)

@app.route("/connect")
def connect():
    global connected
    connected, msg = connect_opc()
    flash("✅ Connected to OPC Server" if connected else f"❌ Failed to connect: {msg}")
    return redirect(url_for("index"))

@app.route("/disconnect")
def disconnect():
    global connected
    connected, msg = disconnect_opc()
    flash("🔌 Disconnected from OPC Server" if not connected else f"❗ Disconnection failed: {msg}")
    return redirect(url_for("index"))

@app.route("/check")
def check():
    global live_data
    if not connected:
        flash("❌ Cannot read data. OPC is not connected.")
    else:
        success, data = read_valve_feedback()
        if success:
            live_data = data
            flash("✅ Valve status updated from OPC")
        else:
            flash("❌ Failed to read from OPC")
    return redirect(url_for("index"))

@app.route("/command/<valve>/<int:state>")
def command(valve, state):
    success, msg = send_command_to_valve(valve, state)
    flash(f"✅ {msg}" if success else f"❌ {msg}")
    return redirect(url_for("index"))

@app.route("/download")
def download():
    print("📦 /download route called")
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    filename = f"Valve_Readiness_Report_{datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.pdf"
    output_path = filename

    # Render the main body
    rendered = render_template("report.html", valves=valves, connected=connected, data=live_data, for_pdf=True)


    # Render header and footer templates with current timestamp
    header_html = render_template("pdf_header.html", now=now_str)
    footer_html = render_template("pdf_footer.html")

    # Save header/footer as temp files
    with open("header_temp.html", "w", encoding="utf-8") as f:
        f.write(header_html)
    with open("footer_temp.html", "w", encoding="utf-8") as f:
        f.write(footer_html)

    config = pdfkit.configuration(wkhtmltopdf=r'C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe')
    options = {
        "enable-local-file-access": "",
        "page-size": "A4",
        "margin-top": "20mm",
        "margin-bottom": "15mm",
        "margin-left": "10mm",
        "margin-right": "10mm",
        "encoding": "UTF-8",
        "no-outline": None,
        "header-html": "header_temp.html",
        "footer-html": "footer_temp.html",
        "header-spacing": "5",
        "footer-spacing": "5"
    }

    try:
        pdfkit.from_string(rendered, output_path, configuration=config, options=options)
        flash("📄 Report downloaded successfully.")
        return send_file(output_path, as_attachment=True)
    except Exception as e:
        flash(f"❌ Report download failed: {e}")
        return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True)
