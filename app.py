from flask import Flask, render_template, jsonify, request
import subprocess
import threading
import pandas as pd
import os

app = Flask(__name__)

# =====================================================
# CONFIG
# =====================================================

OUTPUT_FILE = r"C:\VGP\hasil_vgp_test_10.xlsx"

# =====================================================
# GLOBAL LOG
# =====================================================

log_output = []

# =====================================================
# HOME
# =====================================================

@app.route("/")
def index():

    return render_template("index.html")

# =====================================================
# START ANALYSIS
# =====================================================

@app.route("/start-analysis", methods=["POST"])
def start_analysis():

    thread = threading.Thread(
        target=run_main
    )

    thread.start()

    return jsonify({
        "status": "success"
    })

# =====================================================
# RUN MAIN.PY
# =====================================================

def run_main():

    global log_output

    log_output.clear()

    process = subprocess.Popen(

        ["python", "main.py"],

        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,

        text=True
    )

    for line in process.stdout:

        log_output.append(line)

# =====================================================
# GET LOG
# =====================================================

@app.route("/logs")
def logs():

    return jsonify(log_output)

# =====================================================
# GET RESULTS
# =====================================================

@app.route("/results")
def results():

    if not os.path.exists(OUTPUT_FILE):

        return jsonify([])

    df = pd.read_excel(OUTPUT_FILE)

    return jsonify(
        df.to_dict(orient="records")
    )

# =====================================================
# ADD DATA
# =====================================================

@app.route("/add", methods=["POST"])
def add_data():

    data = request.json

    if os.path.exists(OUTPUT_FILE):

        df = pd.read_excel(OUTPUT_FILE)

    else:

        df = pd.DataFrame()

    df = pd.concat([
        df,
        pd.DataFrame([data])
    ])

    df.to_excel(
        OUTPUT_FILE,
        index=False
    )

    return jsonify({
        "status":"added"
    })

# =====================================================
# DELETE DATA
# =====================================================

@app.route("/delete/<int:index>", methods=["DELETE"])
def delete_data(index):

    df = pd.read_excel(OUTPUT_FILE)

    df = df.drop(index)

    df.to_excel(
        OUTPUT_FILE,
        index=False
    )

    return jsonify({
        "status":"deleted"
    })

# =====================================================
# UPDATE DATA
# =====================================================

@app.route("/update/<int:index>", methods=["POST"])
def update_data(index):

    data = request.json

    df = pd.read_excel(OUTPUT_FILE)

    for key in data:

        df.loc[index, key] = data[key]

    df.to_excel(
        OUTPUT_FILE,
        index=False
    )

    return jsonify({
        "status":"updated"
    })

# =====================================================

if __name__ == "__main__":

    app.run(
        debug=True
    )