import os
import json
import base64
import requests
import pandas as pd

from PIL import Image

# =====================================================
# CONFIG
# =====================================================

EXCEL_FILE = r"C:\VGP\cgtn_visual_analysis_60s.xlsx"

FRAME_BASE_DIR = r"C:\Users\ASUS\Downloads\cgtn_screenshot_tool\cgtn_screenshot_tool\screenshots_temp_60s"

OUTPUT_FILE = r"C:\VGP\hasil_vgp_test_10.xlsx"

TARGET_VIDEOS = [

    "YzpcWRZydb8",
    "wkFUKynGJgc",
    "1D8y5XPgnB8"

]

# =====================================================
# LOAD EXCEL
# =====================================================

print("READING EXCEL...")

df = pd.read_excel(EXCEL_FILE)

print("EXCEL LOADED")

# =====================================================
# FILTER TARGET VIDEOS
# =====================================================

df = df[
    df["Video ID"].isin(TARGET_VIDEOS)
]

print("===================================")
print("TARGET VIDEOS:")
print(TARGET_VIDEOS)
print("===================================")

print(f"TOTAL ROWS : {len(df)}")

# =====================================================
# FORMAT FRAME NUMBER
# =====================================================

def format_frame_number(frame_number):

    try:

        return str(
            int(frame_number)
        ).zfill(5)

    except:

        return None

# =====================================================
# CROP YOUTUBE VIDEO
# =====================================================

def crop_youtube_player(image):

    width, height = image.size

    left = 0
    top = int(height * 0.05)

    right = int(width * 0.72)

    bottom = int(height * 0.90)

    return image.crop(
        (left, top, right, bottom)
    )

# =====================================================
# IMAGE TO BASE64
# =====================================================

def image_to_base64(path):

    with open(path, "rb") as img:

        return base64.b64encode(
            img.read()
        ).decode("utf-8")

# =====================================================
# VGP PROMPT
# =====================================================

PROMPT = """
You are an expert Visual Global Politics analyst.

Analyze ONLY the main YouTube video frame.

Ignore:
- YouTube sidebar
- recommendations
- thumbnails
- interface

Choose ONE dominant code for each category.

A:
A1 leader diplomacy
A2 multilateral official
A3 public/civilian
A4 military/security

G:
G1 infrastructure
G2 maritime
G3 economic city
G4 rural area

S:
S1 flags/national identity
S2 technology
S3 economy/finance
S4 culture/soft power

N:
N1 cooperation
N2 China leadership
N3 external threat
N4 global south solidarity

T:
T1 low angle
T2 aerial shot
T3 emotional close-up
T4 wide establishing shot

If absent:
write TIDAK ADA

Return ONLY JSON.

Example:

{
"A":"A1",
"G":"G2",
"S":"S1",
"N":"N1",
"T":"T3"
}
"""

# =====================================================
# LOAD EXISTING RESULT
# =====================================================

if os.path.exists(OUTPUT_FILE):

    old_df = pd.read_excel(
        OUTPUT_FILE
    )

    results = old_df.to_dict(
        orient="records"
    )

    print("OLD RESULT LOADED")

else:

    results = []

# =====================================================
# EXISTING CHECK
# =====================================================

existing_keys = set()

for item in results:

    key = (
        str(item["Video_ID"]),
        str(item["Frame"])
    )

    existing_keys.add(key)

# =====================================================
# PROCESS
# =====================================================

for index, row in df.iterrows():

    try:

        # =============================================
        # VIDEO ID
        # =============================================

        video_id = str(
            row["Video ID"]
        ).strip()

        # =============================================
        # FRAME NUMBER
        # =============================================

        frame_number = row["Frame ke-"]

        formatted_frame = format_frame_number(
            frame_number
        )

        if not formatted_frame:

            continue

        # =============================================
        # SKIP EXISTING
        # =============================================

        current_key = (
            video_id,
            formatted_frame
        )

        if current_key in existing_keys:

            print(f"SKIP EXISTING : {current_key}")

            continue

        # =============================================
        # BUILD FILE NAME
        # =============================================

        frame_filename = (
            f"frame_{formatted_frame}_{video_id}.jpg"
        )

        frame_path = os.path.join(

            FRAME_BASE_DIR,

            f"frames_{video_id}",

            frame_filename
        )

        print("\n===================================")
        print(f"VIDEO : {video_id}")
        print(f"FRAME : {formatted_frame}")
        print(frame_filename)
        print("===================================")

        # =============================================
        # CHECK FILE
        # =============================================

        if not os.path.exists(frame_path):

            print("FRAME NOT FOUND")

            continue

        # =============================================
        # OPEN IMAGE
        # =============================================

        image = Image.open(
            frame_path
        ).convert("RGB")

        # =============================================
        # CROP MAIN VIDEO
        # =============================================

        image = crop_youtube_player(
            image
        )

        temp_path = "temp_frame.jpg"

        image.save(temp_path)

        # =============================================
        # BASE64
        # =============================================

        image_base64 = image_to_base64(
            temp_path
        )

        # =============================================
        # REQUEST TO OLLAMA
        # =============================================

        response = requests.post(

            "http://localhost:11434/api/generate",

            json={

                "model": "llava",

                "prompt": PROMPT,

                "images": [image_base64],

                "stream": False
            }
        )

        result = response.json()["response"]

        print("\nAI RESULT:")
        print(result)

        # =============================================
        # EXTRACT JSON
        # =============================================

        try:

            start = result.find("{")

            end = result.rfind("}") + 1

            json_text = result[start:end]

            parsed = json.loads(
                json_text
            )

        except:

            parsed = {

                "A":"TIDAK ADA",
                "G":"TIDAK ADA",
                "S":"TIDAK ADA",
                "N":"TIDAK ADA",
                "T":"TIDAK ADA"
            }

        # =============================================
        # SAVE RESULT
        # =============================================

        results.append({

            "Video_ID":
                video_id,

            "Frame":
                formatted_frame,

            "Frame_File":
                frame_filename,

            "A":
                parsed.get(
                    "A",
                    "TIDAK ADA"
                ),

            "G":
                parsed.get(
                    "G",
                    "TIDAK ADA"
                ),

            "S":
                parsed.get(
                    "S",
                    "TIDAK ADA"
                ),

            "N":
                parsed.get(
                    "N",
                    "TIDAK ADA"
                ),

            "T":
                parsed.get(
                    "T",
                    "TIDAK ADA"
                )
        })

        # =============================================
        # UPDATE EXISTING
        # =============================================

        existing_keys.add(
            current_key
        )

        # =============================================
        # SAVE LIVE
        # =============================================

        save_df = pd.DataFrame(results)

        save_df.to_excel(
            OUTPUT_FILE,
            index=False
        )

        print("SAVED")

    except Exception as e:

        print("FRAME ERROR")
        print(str(e))

print("\nDONE")
print(OUTPUT_FILE)