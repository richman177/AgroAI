from fastapi import FastAPI, File, UploadFile, Request
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from PIL import Image
import numpy as np
import tensorflow as tf
import io

app = FastAPI(title="AgroAI")

# Static жана templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Модель жүктөө
MODEL_PATH = "model/AgroAI_Tomato.h5"
model = tf.keras.models.load_model(MODEL_PATH)

CLASS_NAMES = [
    "Healthy",
    "Early_blight",
    "Late_blight",
    "Leaf_Mold",
    "Septoria_leaf_spot",
    "Bacterial_spot"
]

TREATMENT_GUIDE = {
    "Healthy": {
        "advice_kg": "Өсүмдүк соо. Алдын алуу режимин сактаңыз.",
        "advice_ru": "Растение здоровое. Соблюдайте профилактический режим."
    },
    "Early_blight": {
        "advice_kg": "Фунгицид колдонуу сунушталат.",
        "advice_ru": "Рекомендуется применение фунгицида."
    },
    "Late_blight": {
        "advice_kg": "Шашылыш дарылоо керек.",
        "advice_ru": "Необходимо срочное лечение."
    },
    "Leaf_Mold": {
        "advice_kg": "Желдетүүнү жакшыртып, фунгицид колдонуңуз.",
        "advice_ru": "Улучшите вентиляцию и примените фунгицид."
    },
    "Septoria_leaf_spot": {
        "advice_kg": "Инфекцияланган жалбырактарды алып салуу керек.",
        "advice_ru": "Удалите зараженные листья."
    },
    "Bacterial_spot": {
        "advice_kg": "Жез негизиндеги дарыларды колдонуңуз.",
        "advice_ru": "Используйте препараты на основе меди."
    }
}

DISEASE_TRANSLATIONS = {
    "Healthy": {"kg": "Соо өсүмдүк", "ru": "Здоровое растение"},
    "Early_blight": {"kg": "Эрте күйүк", "ru": "Ранняя гниль"},
    "Late_blight": {"kg": "Кеч күйүк", "ru": "Поздняя гниль"},
    "Leaf_Mold": {"kg": "Жалбырак көгөрүшү", "ru": "Плесень листа"},
    "Septoria_leaf_spot": {"kg": "Септориоз", "ru": "Септориоз"},
    "Bacterial_spot": {"kg": "Бактериялык так", "ru": "Бактериальная пятнистость"}
}

def preprocess_image(image_bytes):
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    image = image.resize((224, 224))
    img_array = np.array(image) / 255.0
    img_array = np.expand_dims(img_array, axis=0)
    return img_array

@app.get("/")
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    if not file.content_type.startswith("image/"):
        return JSONResponse(status_code=400, content={"error": "Invalid file type"})

    image_bytes = await file.read()
    img = preprocess_image(image_bytes)

    preds = model.predict(img)
    class_index = int(np.argmax(preds))
    confidence = float(np.max(preds))

    disease_en = CLASS_NAMES[class_index]

    return {
        "disease": DISEASE_TRANSLATIONS[disease_en],
        "confidence": confidence,
        "recommendation": TREATMENT_GUIDE[disease_en]
    }
