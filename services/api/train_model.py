from ultralytics import YOLO

# Initialize the model with the YOLOv11 (or the desired faster version)
model = YOLO("yolo11m.pt")

# Start training with the updated dataset paths
results = model.train(data="drone_dataset/data.yaml", epochs=200, imgsz=640)

# Print message when training is complete
print("✅ Model training complete.")
print("📍 Model saved to:", model.ckpt_path or "runs/detect/train/weights/best.pt")

# Evaluate the model on the validation dataset
metrics = model.val()

# Print evaluation metrics (accuracy-like metrics)
print("\n📊 Evaluation Metrics:")
print(f"mAP50: {metrics.box.map50:.4f}")  # mAP at IoU 0.5
print(f"mAP50-95: {metrics.box.map:.4f}")  # mAP at IoU 0.5 to 0.95
print(f"Precision: {metrics.box.precision:.4f}")
print(f"Recall: {metrics.box.recall:.4f}")

# Optionally, save the evaluation metrics to a text file
with open("metrics.txt", "w") as f:
    f.write("📊 Evaluation Metrics:\n")
    f.write(f"mAP50: {metrics.box.map50:.4f}\n")
    f.write(f"mAP50-95: {metrics.box.map:.4f}\n")
    f.write(f"Precision: {metrics.box.precision:.4f}\n")
    f.write(f"Recall: {metrics.box.recall:.4f}\n")

