from fastapi import FastAPI
from pydantic import BaseModel, HttpUrl, validator
from fastapi.responses import JSONResponse
import torch
import json
from transformers import CLIPProcessor, CLIPModel

from clip_process import classify_image_main

app = FastAPI()

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32").to(device)
processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32", use_fast=False)

# ----- Pydantic model (accepts only class name, not class list) ----- 
class ImageRequest(BaseModel):
    parent_cat: int
    purl: HttpUrl
    did: str
    pid: int
    cl: str  # Category name as string, e.g., "Salon" or "Automobile"

    @validator("cl")
    def cl_must_not_be_empty(cls, v):
        if not v or not isinstance(v, str):
            raise ValueError("Field 'cl' must be a non-empty string representing the class name")
        return v

@app.get("/")
def read_root():
    return {"status": "ok"}

@app.post("/cp/api/v1/rel_classify")
def classify_image(request: ImageRequest):
    """
    Accepts:
        • parent_cat, purl, did, pid (unchanged)
        • cl: string - the category name ("Salon", "Automobile", etc.)
    Returns:
        • Classification results only within prompts for the specified class
    """
    try:
        # Load only the relevant category from the prompt JSON
        with open("prompt.json", "r", encoding="utf-8") as f:
            prompt_json = json.load(f)
        chosen_class = request.cl.strip()

        if chosen_class not in prompt_json:
            return JSONResponse(
                status_code=400,
                content={
                    "response": {},
                    "error_code": 1,
                    "message": f"Class '{chosen_class}' not found in prompt JSON"
                }
            )

        selected_prompts = [
            {"cl_id": item["C_id"], "cl_name": item["name"], "prompt": item["prompt"]}
            for item in prompt_json[chosen_class]
        ]

        data = {
            "docid": request.did,
            "pid": request.pid,
            "purl": str(request.purl),
            "cl": chosen_class,  # Pass class name (for strictness in classify_image_main)
            "parent_cat": request.parent_cat,
            "prompt_override": selected_prompts,  # Optional, if needed by classify_image_main
        }

        result = classify_image_main(
            data=data,
            processor=processor,
            model=model,
            device=device
        )

    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "response": {},
                "error_code": 1,
                "message": f"An error occurred while processing the image: {e}"
            }
        )

    return result
