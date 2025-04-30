import os
import subprocess
import whisper
import requests
import json
from flask import Flask, request, jsonify

app = Flask(__name__)

# Read from the environment; never hardcode keys (see .env.example)
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
# Correct model and endpoint
GEMINI_API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"

def extract_audio(video_path, audio_path):
    print("Extracting audio using ffmpeg...")
    command = [
        "ffmpeg",
        "-y",
        "-i", video_path,
        "-vn",
        "-acodec", "mp3",
        audio_path
    ]
    subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    print(f"Audio extracted and saved to {audio_path}")

def transcribe_audio(audio_path):
    print("Transcribing audio using Whisper...")
    model = whisper.load_model("tiny")
    result = model.transcribe(audio_path)
    print("Transcription complete.")
    return result['text']

def summarize_text(text):
    print("Summarizing text using Gemini API...")
    headers = {
        "Content-Type": "application/json"
    }
    data = {
        "contents": [
            {
                "parts": [
                    {
                        "text": f"Summarize the following transcript:\n\n{text}"
                    }
                ]
            }
        ]
    }

    response = requests.post(GEMINI_API_URL, headers=headers, json=data)

    if response.status_code == 200:
        summary = response.json()['candidates'][0]['content']['parts'][0]['text']
        print("Summarization complete.")
        return summary
    else:
        print("Error:", response.status_code, response.text)
        return "Failed to summarize."

@app.route('/summarize', methods=['POST'])
def summarize_video():
    if 'video' not in request.files:
        return jsonify({"error": "No video file provided."}), 400

    video = request.files['video']
    video_path = "uploaded_video.mp4"
    audio_path = "audio.mp3"

    # Save the uploaded video
    video.save(video_path)

    try:
        # Step 1: Extract Audio
        extract_audio(video_path, audio_path)

        # Step 2: Transcribe Audio
        transcript = transcribe_audio(audio_path)

        # Step 3: Summarize Transcript
        summary = summarize_text(transcript)

        return jsonify({"summary": summary})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        # Cleanup temporary files
        if os.path.exists(video_path):
            os.remove(video_path)
        if os.path.exists(audio_path):
            os.remove(audio_path)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8002, debug=True)
