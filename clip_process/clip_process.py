from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from PIL import Image
import requests
from io import BytesIO
import torch
from transformers import CLIPProcessor, CLIPModel

app = FastAPI()

# Set device to GPU if available, else CPU
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# Load the model and processor once
model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32").to(device)
processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")

class ImageRequest(BaseModel):
    product_url: str

@app.get("/")
def read_root():
    return {"status": "ok"}

@app.post("/classify")
def classify_image(req: ImageRequest):
    try:
        response = requests.get(req.product_url, timeout=10)
        image = Image.open(BytesIO(response.content)).convert("RGB")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not load image from URL: {e}")

    labels = [
        "a photo of a business card with contact details",
        "a photo of a promotional poster with event info"
    ]

    # Prepare inputs for CLIP
    inputs = processor(text=labels, images=image, return_tensors="pt", padding=True)
    inputs = {k: v.to(device) for k, v in inputs.items()}

    with torch.no_grad():
        outputs = model(**inputs)
        probs = outputs.logits_per_image.softmax(dim=1)[0].tolist()

    result = [
        {"label": label, "probability": round(prob * 100, 2)}
        for label, prob in zip(labels, probs)
    ]
    final_pred = labels[probs.index(max(probs))]

    return {
        "predictions": result,
        "final_verdict": final_pred
    }
