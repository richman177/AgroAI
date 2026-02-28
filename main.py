import os
import json
import io
import cv2
import numpy as np
import tensorflow as tf
from PIL import Image
from fastapi import FastAPI, File, UploadFile, Request
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

# ======================
# FASTAPI INIT
# ======================

app = FastAPI(title="AgroAI")

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# ======================
# MODEL LOAD
# ======================

MODEL_PATH = "model/AgroAI_Tomato.keras"

model = tf.keras.models.load_model(
    MODEL_PATH,
    compile=False
)

# ⚠ Бул тартип train_data.class_indices менен бирдей болушу керек
CLASS_NAMES = [
    "Bacterial_spot",
    "Early_blight",
    "Healthy",
    "Late_blight",
    "Leaf_Mold",
    "Mosaic_virus",
    "Septoria_leaf_spot",
    "Spider_mite",
    "Target_Spot",
    "Yellow_Leaf_Curl"
]

LOW_CONFIDENCE_THRESHOLD = 0.6

# ======================
# FILE STRUCTURE SAFETY
# ======================

os.makedirs("static/images", exist_ok=True)

HISTORY_FILE = "history.json"

if not os.path.exists(HISTORY_FILE):
    with open(HISTORY_FILE, "w") as f:
        json.dump([], f)

# ======================
# TRANSLATIONS
# ======================

DISEASE_TRANSLATIONS = {
    "Healthy":{"kg":"Соо өсүмдүк","ru":"Здоровое растение"},
    "Early_blight":{"kg":"Эрте күйүк","ru":"Ранняя гниль"},
    "Late_blight":{"kg":"Кеч күйүк","ru":"Поздняя гниль"},
    "Leaf_Mold":{"kg":"Жалбырак көгөрүшү","ru":"Плесень листа"},
    "Septoria_leaf_spot":{"kg":"Септориоз","ru":"Септориоз"},
    "Bacterial_spot":{"kg":"Бактериялык так","ru":"Бактериальная пятнистость"},
    "Target_Spot":{"kg":"Максат тактары","ru":"Target Spot"},
    "Spider_mite":{"kg":"Өрмөк кенеси","ru":"Паутинный клещ"},
    "Yellow_Leaf_Curl":{"kg":"Сары жалбырак вирусу","ru":"Желтый вирус листа"},
    "Mosaic_virus":{"kg":"Мозаика вирусу","ru":"Вирус мозаики"}
}

# ======================
# IMAGE PREPROCESS
# ======================

def preprocess_image(image_bytes):
    image = Image.open(io.BytesIO(image_bytes))
    if image.mode != "RGB":
        image = image.convert("RGB")

    image = image.resize((224,224))
    img_array = np.array(image, dtype=np.float32) / 255.0
    img_array = np.expand_dims(img_array, axis=0)

    return img_array

# ======================
# GRADCAM (STABLE VERSION)
# ======================

def make_gradcam_heatmap(img_array):

    last_conv_layer = model.get_layer("out_relu")

    grad_model = tf.keras.models.Model(
        inputs=model.input,
        outputs=[last_conv_layer.output, model.output]
    )

    with tf.GradientTape() as tape:
        conv_outputs, predictions = grad_model(img_array)

        if isinstance(predictions, list):
            predictions = predictions[0]

        class_index = int(tf.argmax(predictions[0]).numpy())
        loss = predictions[:, class_index]

    grads = tape.gradient(loss, conv_outputs)

    pooled_grads = tf.reduce_mean(grads, axis=(0,1,2))

    conv_outputs = conv_outputs[0]
    heatmap = conv_outputs * pooled_grads
    heatmap = tf.reduce_sum(heatmap, axis=-1)

    heatmap = tf.maximum(heatmap, 0)
    heatmap /= (tf.reduce_max(heatmap) + 1e-8)

    return heatmap.numpy()

# ======================
# ROUTES
# ======================

@app.get("/")
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/predict")
async def predict(file: UploadFile = File(...)):

    if not file.content_type.startswith("image/"):
        return JSONResponse(status_code=400, content={"error":"Invalid file type"})

    try:
        image_bytes = await file.read()
        img = preprocess_image(image_bytes)

        preds = model.predict(img, verbose=0)
        class_index = int(np.argmax(preds))
        confidence = float(np.max(preds))

        disease_en = CLASS_NAMES[class_index]

        # ======================
        # GRADCAM OVERLAY
        # ======================

        heatmap = make_gradcam_heatmap(img)
        heatmap = cv2.resize(heatmap, (224,224))
        heatmap = np.uint8(255 * heatmap)
        heatmap = cv2.applyColorMap(heatmap, cv2.COLORMAP_JET)

        original = (img[0] * 255).astype(np.uint8)

        overlay = cv2.addWeighted(original, 0.6, heatmap, 0.4, 0)

        heatmap_path = "static/images/heatmap.jpg"
        cv2.imwrite(heatmap_path, overlay)

        # ======================
        # SAVE HISTORY
        # ======================

        with open(HISTORY_FILE,"r") as f:
            history = json.load(f)

        history.append({
            "disease": disease_en,
            "confidence": confidence
        })

        with open(HISTORY_FILE,"w") as f:
            json.dump(history,f)

        return {
            "disease": DISEASE_TRANSLATIONS[disease_en],
            "confidence": confidence,
            "low_confidence": confidence < LOW_CONFIDENCE_THRESHOLD,
            "heatmap": "/static/images/heatmap.jpg"
        }

    except Exception as e:
        print("PREDICT ERROR:", e)
        return JSONResponse(
            status_code=500,
            content={"error": str(e)}
        )

@app.get("/history")
def get_history():
    with open(HISTORY_FILE,"r") as f:
        return json.load(f)