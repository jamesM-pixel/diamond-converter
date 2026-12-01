import os
import requests
import uuid
import xml.etree.ElementTree as ET
from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import JSONResponse
import uvicorn
import re

app = FastAPI(title="Stargrown to Nemi Converter")

SOURCE_URL = "http://www.stargrowndiamonds.com/api/getstock?user=dqXuYTvUuMYdrb7uDg+NSQ==&key=VgeXFJFCdGyqC6SJVkvijrYNn1P7yxcDMnyrcQ1Pbqk="

def safe_float(val, default=0.0):
    if not val: return default
    try:
        return float(str(val).replace(',', '.').strip())
    except ValueError:
        return default

@app.get("/inventory")
def get_inventory(x_api_key: str = Header(None)):
    SECRET_KEY = os.environ.get("MY_API_KEY", "fallback_key_for_local_testing")
    if x_api_key != SECRET_KEY:
        raise HTTPException(status_code=401, detail="Invalid API Key")

    try:
        response = requests.get(SOURCE_URL, timeout=30)
        response.raise_for_status()
        
        text_data = response.text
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

            # Более точная имитация структуры Nemi
            record = {
                "id": i + 1,
                "publicId": str(uuid.uuid4()),
                "supplierId": 36,
                "stockId": get_text("Stone_x0020_Id"),
                "status": "AVAILABLE" if get_text("Status") == "S" else "SOLD",
                "isMemoSold": False,
                "soldPrice": 0.0,         # Вместо null
                "soldDiscount": 0.0,      # Вместо null
                "soldAt": "",             # Вместо null
                "pair": "",               # Вместо null
                "pairedStockNum": "",     # Вместо null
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
                "girdle": get_text("Culet"),
                
                # Добавим еще пару полей, которые могут быть обязательными
                "rapRate": safe_float(get_text("RapRate")),
                "lab": get_text("LAB")
            }
            parsed_data.append(record)

        return JSONResponse(content={
            "success": True,
            "message": "Inventory fetched successfully",
            "data": parsed_data
        })
        
    except requests.RequestException as e:
        raise HTTPException(status_code=502, detail=f"Upstream error: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")

@app.get("/health")
def health():
    return {"status": "ok"}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)