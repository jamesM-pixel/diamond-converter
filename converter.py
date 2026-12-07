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

# URL для первого поставщика (Stargrown)
SOURCE_URL_1 = "http://www.stargrowndiamonds.com/api/getstock?user=dqXuYTvUuMYdrb7uDg+NSQ==&key=VgeXFJFCdGyqC6SJVkvijrYNn1P7yxcDMnyrcQ1Pbqk="
# URL для второго поставщика (Bijan)
SOURCE_URL_2 = "https://www.bijandiamonds.com/uploads/LabGrown.txt"

def safe_float(val, default=0.0):
    if not val: return default
    try:
        return float(str(val).replace(',', '.').strip())
    except ValueError:
        return default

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

        record = {
            "id": i + 1,
            "publicId": str(uuid.uuid4()),
            "supplierId": 36,
            "stockId": get_text("Stone_x0020_Id"),
            "status": "AVAILABLE" if get_text("Status") == "S" else "SOLD",
            "isMemoSold": False,
            "soldPrice": 0.0,
            "soldDiscount": 0.0,
            "soldAt": "",
            "pair": "",
            "pairedStockNum": "",
            "shape": get_text("Shape"),
            "color": get_text("Color"),
            "clarity": get_text("Clarity"),
            "cut": get_text("Cut"),
            "polish": get_text("Polish"),
            "symmetry": get_text("Symmetry"),
            "fluorescence": get_text("FL"),
            "weight": safe_float(get_text("Carat")),
            "pricePerCarat": safe_float(get_text("Price_x002F_Ct")),
            "finalPrice": safe_float(get_text("Amount")),
            "discount": safe_float(get_text("Disc_x0020__x0025_")),
            "pricePerCaratINR": safe_float(get_text("RapRate")),
            "certificate": get_text("LAB"),
            "certificateNumber": get_text("Certificate_x0020_No"),
            "measurements": get_text("Measurement"),
            "table": safe_float(get_text("Tab_x0025_")),
            "depth": safe_float(get_text("TotDepth_x0020__x0025_")),
            "imageUrl": get_text("Image"),
            "videoUrl": get_text("Video"),
            "girdle": get_text("Culet")
        }
        parsed_data.append(record)
    return parsed_data

# ==========================================
# ПАРСЕР ДЛЯ ВТОРОГО ПОСТАВЩИКА (Bijan)
# ==========================================
def parse_bijan(text_data):
    parsed_data = []
    # Используем csv.DictReader для автоматического сопоставления заголовков и значений
    f = io.StringIO(text_data)
    reader = csv.DictReader(f)
    
    for i, row in enumerate(reader):
        # Проверяем, что это не пустая строка
        if not row.get("Shape") and not row.get("Stock"):
            continue

        record = {
            "id": i + 1,
            "publicId": str(uuid.uuid4()),
            "supplierId": 37, # Придумаем новый ID для второго поставщика
            "stockId": row.get("Stock", ""),
            "status": "AVAILABLE" if row.get("Availability") == "Available" else "MEMO",
            "isMemoSold": False,
            "soldPrice": 0.0,
            "soldDiscount": 0.0,
            "soldAt": "",
            "pair": row.get("Is Matched Pair", ""),
            "pairedStockNum": row.get("Matching Stock #", ""),
            "shape": row.get("Shape", ""),
            "color": row.get("Color", ""),
            "clarity": row.get("Clarity", ""),
            "cut": row.get("Cut Grade", ""), # В CSV это Cut Grade
            "polish": row.get("Polish", ""),
            "symmetry": row.get("Symmetry", ""),
            "fluorescence": row.get("Fluorescence Color", ""),
            "weight": safe_float(row.get("Carat Weight")),
            "pricePerCarat": safe_float(row.get("Price per Carat")),
            "finalPrice": safe_float(row.get("Carat Weight")) * safe_float(row.get("Price per Carat")), # Считаем итоговую
            "discount": 0.0, # В CSV скидки нет, ставим 0
            "pricePerCaratINR": 0.0, # В CSV нет INR
            "certificate": row.get("Lab", ""),
            "certificateNumber": row.get("Certificate ID", ""),
            "measurements": row.get("Dimensions", ""),
            "table": safe_float(row.get("Table %")),
            "depth": safe_float(row.get("Depth %")),
            "imageUrl": "", # В CSV нет прямой ссылки на картинку, только сертификат и видео
            "videoUrl": row.get("External Url", ""),
            "girdle": row.get("Girdle (thinnest)", "")
        }
        parsed_data.append(record)
    return parsed_data

# ==========================================
# ЭНДПОИНТЫ
# ==========================================

@app.get("/inventory")
def get_inventory_vendor1(x_api_key: str = Header(None)):
    """Эндпоинт для первого поставщика (Stargrown)"""
    SECRET_KEY = os.environ.get("MY_API_KEY", "fallback_key_for_local_testing")
    if x_api_key != SECRET_KEY:
        raise HTTPException(status_code=401, detail="Invalid API Key")

    try:
        response = requests.get(SOURCE_URL_1, timeout=30)
        response.raise_for_status()
        data = parse_stargrown(response.text)
        
        return JSONResponse(content={
            "success": True,
            "message": "Inventory fetched successfully (Stargrown)",
            "data": data
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")

@app.get("/inventory/vendor2")
def get_inventory_vendor2(x_api_key: str = Header(None)):
    """Эндпоинт для второго поставщика (Bijan)"""
    # Можно использовать тот же ключ, или сделать отдельный
    SECRET_KEY = os.environ.get("MY_API_KEY", "fallback_key_for_local_testing")
    if x_api_key != SECRET_KEY:
        raise HTTPException(status_code=401, detail="Invalid API Key")

    try:
        response = requests.get(SOURCE_URL_2, timeout=30)
        response.raise_for_status()
        data = parse_bijan(response.text)
        
        return JSONResponse(content={
            "success": True,
            "message": "Inventory fetched successfully (Bijan)",
            "data": data
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")

@app.get("/health")
def health():
    return {"status": "ok"}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)