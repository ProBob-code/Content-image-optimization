from fastapi.responses import JSONResponse
from PIL import Image
import requests
from io import BytesIO
import torch
import json

def classify_image_main(
    data, processor, model, device,
    prompt_json_path="prompt.json"
):
    response = {}
    purl = data.get("purl")
    selected_class = data.get("cl")  # expects a string like "Salon", "Automobile", etc.

    # Load and use only prompts for the specified class
    try:
        with open(prompt_json_path, "r", encoding="utf-8") as f:
            prompt_dict = json.load(f)
        if selected_class not in prompt_dict:
            return JSONResponse(
                status_code=400,
                content={
                    "response": response,
                    "error_code": 1,
                    "message": f"Class '{selected_class}' not found in prompt JSON."
                }
            )
        prompts = [
            (entry["C_id"], entry["name"], entry["prompt"])
            for entry in prompt_dict[selected_class]
        ]
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "response": response,
                "error_code": 1,
                "message": f"Error loading prompt JSON: {e}"
            }
        )

    # Fetch the image from the URL
    try:
        img_response = requests.get(purl, timeout=10)
        image = Image.open(BytesIO(img_response.content)).convert("RGB")
    except Exception as e:
        return JSONResponse(
            status_code=400,
            content={
                "response": response,
                "error_code": 1,
                "message": f"An error occurred while processing the image: {e}"
            }
        )

    # Model Inference
    try:
        prompt_labels = [item[2] for item in prompts]
        inputs = processor(text=prompt_labels, images=image, return_tensors="pt", padding=True, truncation=True)
        inputs = {k: v.to(device) for k, v in inputs.items()}

        with torch.no_grad():
            outputs = model(**inputs)
            probs = outputs.logits_per_image.softmax(dim=1)[0].tolist()

        result = [
            {"cl_id": item[0], "cl_name": item[1], "probability": round(prob * 100, 2)}
            for item, prob in zip(prompts, probs)
        ]
        max_idx = probs.index(max(probs))
        final_pred = result[max_idx]
        final_pred["p1_rel"] = 0 if final_pred.get("cl_id") == 0 else 1

        response = {
            "verdict": final_pred
        }
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "response": response,
                "error_code": 1,
                "message": f"An error occurred while processing the image: {e}"
            }
        )

    # Add tracking identifiers
    response.update({
        "purl": data.get("purl"),
        "docid": data.get("docid"),
        "pid": data.get("pid"),
        "parent_cat": data.get("parent_cat"),
    })

    return JSONResponse(
        status_code=200,
        content={
            "response": response,
            "error_code": 0,
            "message": "predictions made successfully"
        }
    )
