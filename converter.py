import requests
import uuid
import xml.etree.ElementTree as ET
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
import uvicorn
import re

app = FastAPI(title="Stargrown to Nemi Converter")

SOURCE_URL = "http://www.stargrowndiamonds.com/api/getstock?user=dqXuYTvUuMYdrb7uDg+NSQ==&key=VgeXFJFCdGyqC6SJVkvijrYNn1P7yxcDMnyrcQ1Pbqk="

def safe_float(val):
    if not val: return None
    try:
        return float(str(val).replace(',', '.').strip())
    except ValueError:
        return None

@app.get("/inventory")
def get_inventory():
    try:
        response = requests.get(SOURCE_URL, timeout=30)
        response.raise_for_status()
        
        text_data = response.text
        
        # Отрезаем мусор, если он есть после закрывающего тега
        match = re.search(r'</Inventory>', text_data, re.IGNORECASE)
        if match:
            text_data = text_data[:match.end()]
            
        # Парсим чистый XML
        root = ET.fromstring(text_data)
        
        parsed_data = []
        
        # Находим все блоки ExcelData (каждый блок = один камень)
        stones = root.findall('.//ExcelData')
        
        for i, stone in enumerate(stones):
            # Функция для безопасного получения текста тега
            def get_text(tag_name):
                el = stone.find(tag_name)
                return el.text.strip() if el is not None and el.text else ""

            # Собираем данные, используя точные имена тегов из XML
            record = {
                "stockId": get_text("Stone_x0020_Id"),
                "status": get_text("Status") or "S",
                "imageUrl": get_text("Image"),
                "shape": get_text("Shape"),
                "color": get_text("Color"),
                "clarity": get_text("Clarity"),
                "cut": get_text("Cut"),
                "polish": get_text("Polish"),
                "symmetry": get_text("Symmetry"),
                "fluorescence": get_text("FL"),
                "weight": safe_float(get_text("Carat")),           # В XML это Carat
                "discount": safe_float(get_text("Disc_x0020__x0025_")), # Disc %
                "pricePerCarat": safe_float(get_text("Price_x002F_Ct")), # Price/Ct
                "finalPrice": safe_float(get_text("Amount")),      # Amount
                "pricePerCaratINR": safe_float(get_text("RapRate")),
                "certificate": get_text("LAB"),
                "certificateNumber": get_text("Certificate_x0020_No"),
                "measurements": get_text("Measurement"),
                "table": safe_float(get_text("Tab_x0025_")),       # Tab %
                "depth": safe_float(get_text("TotDepth_x0020__x0025_")), # TotDepth %
                "price1": safe_float(get_text("Eye_x0020_Clean")), # Пример
                "price2": safe_float(get_text("Key_x0020_To_x0020_Sym")),
                "price3": safe_float(get_text("Shade")),
                "price4": safe_float(get_text("TabBlack")),
                "price5": safe_float(get_text("CenterInc")),
                "girdle": get_text("Culet"),
                
                "publicId": str(uuid.uuid4()),
                "id": i + 1
            }
            parsed_data.append(record)

        return JSONResponse(content={
            "success": True,
            "data": parsed_data,
            "message": f"Converted {len(parsed_data)} records"
        })
        
    except requests.RequestException as e:
        raise HTTPException(status_code=502, detail=f"Ошибка при запросе к источнику: {str(e)}")
    except ET.ParseError as e:
        raise HTTPException(status_code=500, detail=f"Ошибка парсинга XML: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Внутренняя ошибка: {str(e)}")

@app.get("/health")
def health():
    return {"status": "ok"}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)