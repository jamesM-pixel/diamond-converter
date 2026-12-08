import os
import requests
import uuid
import xml.etree.ElementTree as ET
from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import JSONResponse
import uvicorn
import re
import csv
import io

app = FastAPI(title="Diamond Converter API")

SOURCE_URL_1 = "http://www.stargrowndiamonds.com/api/getstock?user=dqXuYTvUuMYdrb7uDg+NSQ==&key=VgeXFJFCdGyqC6SJVkvijrYNn1P7yxcDMnyrcQ1Pbqk="
SOURCE_URL_2 = "https://www.bijandiamonds.com/uploads/LabGrown.txt"

def safe_float(val, default=0.0):
    if not val: return default
    try:
        return float(str(val).replace(',', '.').strip())
    except ValueError:
        return default

def safe_str(val):
    return str(val) if val is not None else ""

# ==========================================
# ПАРСЕР ДЛЯ ПЕРВОГО ПОСТАВЩИКА (Stargrown)
# ==========================================
def parse_stargrown(text_data):
    match = re.search(r'</Inventory>', text_data, re.IGNORECASE)
    if match:
        text_data = text_data[:match.end()]
        
    root = ET.fromstring(text_data)
    parsed_data = []
    stones = root.findall('.//ExcelData')
    
    for i, stone in enumerate(stones):
        def get_text(tag_name):
            el = stone.find(tag_name)
            return el.text.strip() if el is not None and el.text else ""

        # Генерируем точную копию структуры Nemi
        record = {
            "id": i + 1,
            "publicId": str(uuid.uuid4()),
            "supplierId": 36,
            "stockId": get_text("Stone_x0020_Id"),
            "status": "AVAILABLE" if get_text("Status") == "S" else "MEMO",
            "isMemoSold": False,
            "soldPrice": None,
            "soldDiscount": None,
            "soldAt": None,
            "pair": "No",
            "pairedStockNum": None,
            "holdExpiresAt": None,
            "holdBy": None,
            "holdByName": None,
            "diamondType": "LAB_GROWN",
            "shape": get_text("Shape"),
            "weight": safe_str(get_text("Carat")),
            "color": get_text("Color"),
            "clarity": get_text("Clarity"),
            "cut": get_text("Cut") or None,
            "polish": get_text("Polish"),
            "symmetry": get_text("Symmetry"),
            "fluorescenceIntensity": get_text("FL"),
            "fluorescenceColor": None,
            "fancyColor": None,
            "fancyColorIntensity": None,
            "fancyColorOvertone": None,
            "pricePerCarat": safe_str(get_text("Price_x002F_Ct")),
            "finalPrice": safe_str(get_text("Amount")),
            "lab": get_text("LAB"),
            "certificateNumber": get_text("Certificate_x0020_No"),
            "certificateComment": None,
            "certificateImage": None,
            "certificateData": None,
            "certificatePdfUrl": None,
            "diamondVideo": get_text("Video") or None,
            "diamondImages": [get_text("Image")] if get_text("Image") else [],
            "measurements": get_text("Measurement"),
            "measurementDepth": get_text("TotDepth_x0020__x0025_") or None,
            "measurementLength": None,
            "measurementWidth": None,
            "lwRatio": None,
            "table": safe_str(get_text("Tab_x0025_")),
            "depth": safe_str(get_text("TotDepth_x0020__x0025_")),
            "crownAngle": None,
            "crownHeight": None,
            "pavilionAngle": None,
            "pavilionDepth": None,
            "girdlePer": None,
            "keyToSymbols": None,
            "laserInscription": None,
            "lotNumber": None,
            "girdleCondition": None,
            "girdleThick": None,
            "girdleThin": None,
            "culetSize": get_text("Culet") or None,
            "culetCondition": None,
            "bgm": None,
            "tinge": None,
            "milky": None,
            "eyeClean": None,
            "heartAndArrow": None,
            "city": None,
            "state": None,
            "country": None,
            "memberComment": None,
            "growthType": None,
            "starLength": None,
            "blackInclusion": None,
            "treatment": None,
            "countryOfOrigin": None,
            "countryOfPolishing": None,
            "temporaryParty": None,
            "category": None,
            "isFeatured": False,
            "isActive": True,
            "seal": False,
            "createdAt": "2026-12-02T13:18:36.333Z",
            "updatedAt": "2026-12-08T12:49:34.909Z",
            "deletedAt": None,
            "isFancyColor": False,
            "isLabGrown": True
        }
        parsed_data.append(record)
    return parsed_data

# ==========================================
# ПАРСЕР ДЛЯ ВТОРОГО ПОСТАВЩИКА (Bijan)
# ==========================================
def parse_bijan(text_data):
    parsed_data = []
    f = io.StringIO(text_data)
    reader = csv.DictReader(f)
    
    for i, row in enumerate(reader):
        if not row.get("Shape") and not row.get("Stock"):
            continue

        record = {
            "id": i + 1,
            "publicId": str(uuid.uuid4()),
            "supplierId": 37,
            "stockId": row.get("Stock", ""),
            "status": "AVAILABLE" if row.get("Availability") == "Available" else "MEMO",
            "isMemoSold": False,
            "soldPrice": None,
            "soldDiscount": None,
            "soldAt": None,
            "pair": row.get("Is Matched Pair", "No"),
            "pairedStockNum": row.get("Matching Stock #", "") or None,
            "holdExpiresAt": None,
            "holdBy": None,
            "holdByName": None,
            "diamondType": "LAB_GROWN",
            "shape": row.get("Shape", ""),
            "weight": safe_str(row.get("Carat Weight")),
            "color": row.get("Color", ""),
            "clarity": row.get("Clarity", ""),
            "cut": row.get("Cut Grade", "") or None,
            "polish": row.get("Polish", ""),
            "symmetry": row.get("Symmetry", ""),
            "fluorescenceIntensity": row.get("Fluorescence Color", ""),
            "fluorescenceColor": None,
            "fancyColor": None,
            "fancyColorIntensity": None,
            "fancyColorOvertone": None,
            "pricePerCarat": safe_str(row.get("Price per Carat")),
            "finalPrice": safe_str(safe_float(row.get("Carat Weight")) * safe_float(row.get("Price per Carat"))),
            "lab": row.get("Lab", ""),
            "certificateNumber": row.get("Certificate ID", ""),
            "certificateComment": None,
            "certificateImage": None,
            "certificateData": None,
            "certificatePdfUrl": row.get("Certificate Image", "") or None,
            "diamondVideo": row.get("External Url", "") or None,
            "diamondImages": [], # У Bijana нет картинок, оставляем пустой массив
            "measurements": row.get("Dimensions", ""),
            "measurementDepth": None,
            "measurementLength": None,
            "measurementWidth": None,
            "lwRatio": None,
            "table": safe_str(row.get("Table %")),
            "depth": safe_str(row.get("Depth %")),
            "crownAngle": safe_str(row.get("Crown Angle")),
            "crownHeight": safe_str(row.get("Crown")),
            "pavilionAngle": safe_str(row.get("Pavilion Angle")),
            "pavilionDepth": safe_str(row.get("Pavilion %")),
            "girdlePer": safe_str(row.get("Girdle %")),
            "keyToSymbols": None,
            "laserInscription": None,
            "lotNumber": None,
            "girdleCondition": row.get("Girdle Condition", "") or None,
            "girdleThick": row.get("Girdle (thickest)", "") or None,
            "girdleThin": row.get("Girdle (thinnest)", "") or None,
            "culetSize": row.get("Culet Size", "") or None,
            "culetCondition": row.get("Culet Condition", "") or None,
            "bgm": None,
            "tinge": None,
            "milky": None,
            "eyeClean": None,
            "heartAndArrow": None,
            "city": row.get("City", "") or None,
            "state": row.get("Stone Location State Prov", "") or None,
            "country": row.get("Stone Location Country", "") or None,
            "memberComment": row.get("Remarks", "") or None,
            "growthType": row.get("Growth Type", "") or None,
            "starLength": None,
            "blackInclusion": None,
            "treatment": None,
            "countryOfOrigin": None,
            "countryOfPolishing": None,
            "temporaryParty": None,
            "category": None,
            "isFeatured": False,
            "isActive": True,
            "seal": False,
            "createdAt": "2026-12-02T13:18:36.333Z",
            "updatedAt": "2026-12-08T12:49:34.909Z",
            "deletedAt": None,
            "isFancyColor": False,
            "isLabGrown": True
        }
        parsed_data.append(record)
    return parsed_data

# ==========================================
# ЭНДПОИНТЫ
# ==========================================

@app.get("/inventory")
def get_inventory_vendor1(x_api_key: str = Header(None)):
    SECRET_KEY = os.environ.get("MY_API_KEY", "fallback_key_for_local_testing")
    if x_api_key != SECRET_KEY:
        raise HTTPException(status_code=401, detail="Invalid API Key")
    try:
        response = requests.get(SOURCE_URL_1, timeout=30)
        response.raise_for_status()
        data = parse_stargrown(response.text)
        return JSONResponse(content={"success": True, "message": "Inventory fetched successfully (Stargrown)", "data": data})
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")

@app.get("/inventory/vendor2")
def get_inventory_vendor2(x_api_key: str = Header(None)):
    SECRET_KEY = os.environ.get("MY_API_KEY", "fallback_key_for_local_testing")
    if x_api_key != SECRET_KEY:
        raise HTTPException(status_code=401, detail="Invalid API Key")
    try:
        response = requests.get(SOURCE_URL_2, timeout=30)
        response.raise_for_status()
        data = parse_bijan(response.text)
        return JSONResponse(content={"success": True, "message": "Inventory fetched successfully (Bijan)", "data": data})
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")

@app.get("/health")
def health():
    return {"status": "ok"}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)