import os
import glob
import json
import requests
import time
from dotenv import load_dotenv
from tqdm import tqdm

load_dotenv()

SARVAM_API_KEY = os.getenv("SARVAM_API_KEY")

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
CHUNKS_DIR = os.path.join(DATA_DIR, "chunks")
PROCESSED_DIR = os.path.join(DATA_DIR, "processed")

os.makedirs(PROCESSED_DIR, exist_ok=True)

def generate_emotion_tag(text, retries=3):
    """
    Calls Sarvam's LLM API to classify the emotion/style using the chat completions endpoint.
    Includes exponential backoff for rate limits.
    """
    url = "https://api.sarvam.ai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {SARVAM_API_KEY}",
        "Content-Type": "application/json"
    }
    
    prompt = (
        f"Categorize the following text into one speaking style/emotion "
        f"from this exact list: [Happy, Sad, Angry, Excited, Neutral, Formal]. "
        f"IMPORTANT: You must return the tag in ENGLISH ONLY, even if the text is in Hindi. "
        f"Return ONLY the one English word.\n\nText: {text}\nEmotion:"
    )
    
    payload = {
        "model": "sarvam-105b",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0
    }
    
    # 1. Added the missing retry loop
    for attempt in range(retries):
        try:
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
            res_json = response.json()
            
            # 2. Correctly parsing the chat completions response structure
            return res_json["choices"][0]["message"]["content"].strip().lower()
            
        except Exception as e:
            # 3. Proper error handling and backoff
            if attempt == retries - 1:
                print(f"API Error after {retries} attempts: {e}")
                return "neutral"
            time.sleep(2 ** attempt)  # Exponential backoff: 1s, 2s, 4s


if __name__ == "__main__":
    if not SARVAM_API_KEY:
        print("Error: SARVAM_API_KEY not found in .env file.")
        exit(1)
        
    txt_files = glob.glob(os.path.join(CHUNKS_DIR, "*.txt"))
    
    if not txt_files:
        print(f"No text chunks found in {CHUNKS_DIR}. Ensure you ran 02_diarize_and_chunk.py.")
        exit(0)
        
    for txt_path in tqdm(txt_files, desc="Tagging Emotions"):
        basename = os.path.basename(txt_path).replace(".txt", "")
        # Audio file path matches text file but with .wav
        chunk_path = txt_path.replace(".txt", ".wav")
        metadata_path = os.path.join(PROCESSED_DIR, f"{basename}.json")
        
        # Skip if already processed
        if os.path.exists(metadata_path):
            continue
            
        # Read pre-transcribed text from diarization step
        with open(txt_path, 'r', encoding='utf-8') as f:
            transcript = f.read().strip()
        
        if transcript:
            emotion = generate_emotion_tag(transcript)
            
            metadata = {
                "id": basename,
                "file_path": chunk_path,
                "text": transcript,
                "emotion": emotion,
                "reviewed": False  # flag for manual curation step
            }
            
            with open(metadata_path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, ensure_ascii=False, indent=2)
                
        # API rate limits courtesy sleep
        time.sleep(1)
