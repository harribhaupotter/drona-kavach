from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from ultralytics import YOLO
from PIL import Image
import io
import base64
import numpy as np
import cv2
from datetime import datetime

app = FastAPI()

# Allow CORS from your frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load both models and move them to GPU
coco_model = YOLO("yolo11m.pt").to("cuda")
custom_model = YOLO("runs/detect/train/weights/best.pt").to("cuda")


# Pydantic models
class ImageData(BaseModel):
    image: str

class DetectionResponse(BaseModel):
    label: str
    timestamp: str
    image: str
    all_detections: list

@app.get("/")
async def read_root():
    return {"message": "Backend is up and running!"}

@app.post("/detect", response_model=DetectionResponse)
async def detect_objects(data: ImageData):
    # Decode base64 image
    header, base64_data = data.image.split(",", 1)
    image_bytes = base64.b64decode(base64_data)
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    image_np = np.array(image)

    # Predict using both models on GPU
    coco_results = coco_model.predict(image_np, imgsz=640, conf=0.5, device="cuda")[0]
    custom_results = custom_model.predict(image_np, imgsz=640, conf=0.5, device="cuda")[0]

    detections = []
    image_with_boxes = image_np.copy()

    # Color for each model
    model_colors = {
        "coco": (255, 0, 0),     # Red for COCO
        "custom": (0, 255, 0)    # Green for custom
    }

    # Draw COCO detections and check for drone
    for box in coco_results.boxes:
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        label = coco_model.names[int(box.cls[0])]
        detections.append({"label": label, "bbox": [x1, y1, x2, y2]})
        cv2.rectangle(image_with_boxes, (x1, y1), (x2, y2), model_colors["coco"], 2)
        cv2.putText(image_with_boxes, label, (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, model_colors["coco"], 2)

        if label.lower() == 'drone':
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            _, buffer = cv2.imencode('.jpg', image_with_boxes)
            encoded_image = base64.b64encode(buffer).decode('utf-8')
            return DetectionResponse(
                label="drone",
                timestamp=timestamp,
                image=f"data:image/jpeg;base64,{encoded_image}",
                all_detections=detections
            )

    # Draw Custom Model detections and check for drone
    for box in custom_results.boxes:
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        label = custom_model.names[int(box.cls[0])]
        detections.append({"label": label, "bbox": [x1, y1, x2, y2]})
        cv2.rectangle(image_with_boxes, (x1, y1), (x2, y2), model_colors["custom"], 2)
        cv2.putText(image_with_boxes, label, (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, model_colors["custom"], 2)

        if label.lower() == 'drone':
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            _, buffer = cv2.imencode('.jpg', image_with_boxes)
            encoded_image = base64.b64encode(buffer).decode('utf-8')
            return DetectionResponse(
                label="drone",
                timestamp=timestamp,
                image=f"data:image/jpeg;base64,{encoded_image}",
                all_detections=detections
            )

    # If no drone detected, return the usual response
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    _, buffer = cv2.imencode('.jpg', image_with_boxes)
    encoded_image = base64.b64encode(buffer).decode('utf-8')

    return DetectionResponse(
        label=detections[0]["label"] if detections else "none",
        timestamp=timestamp,
        image=f"data:image/jpeg;base64,{encoded_image}",
        all_detections=detections
    )
