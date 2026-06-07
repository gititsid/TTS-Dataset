import os
import json
import glob
from datasets import Dataset, Audio, Features, Value
from dotenv import load_dotenv

load_dotenv()
HF_TOKEN = os.getenv("HF_TOKEN")

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
PROCESSED_DIR = os.path.join(DATA_DIR, "processed")

def build_and_push_dataset(repo_id="Riotokyo/Indian_TTS_60m"):
    """
    Collects all approved JSON files, fetches their corresponding WAVs,
    builds a HF dataset, and pushes to the hub.
    """
    json_files = glob.glob(os.path.join(PROCESSED_DIR, "*.json"))
    
    audio_paths = []
    texts = []
    emotions = []
    languages = []
    
    for f in json_files:
        with open(f, 'r', encoding='utf-8') as file:
            data = json.load(file)
            
        # Push only approved chunks
        if data.get("reviewed") and not data.get("rejected"):
            audio_paths.append(data["file_path"])
            texts.append(data["text"])
            emotions.append(data["emotion"])
            
            # Simple heuristic for language - you can hardcode or map depending on filename/source
            if "hindi" in data["file_path"].lower():
                languages.append("hi-IN")
            else:
                languages.append("en-IN")
                
    if not audio_paths:
        print("No approved data found to build the dataset.")
        return
        
    print(f"Building dataset with {len(audio_paths)} approved samples...")
    
    hf_dataset = Dataset.from_dict({
        "audio": audio_paths,
        "text": texts,
        "emotion": emotions,
        "language": languages
    })
    
    # Cast the 'audio' column to HF Audio feature to automatically encode WAV bytes
    hf_dataset = hf_dataset.cast_column("audio", Audio(sampling_rate=16000))
    
    print("Dataset schema:")
    print(hf_dataset)
    
    if not HF_TOKEN:
        print("HF_TOKEN missing in .env! Cannot push to HuggingFace Hub.")
        print("Dataset built locally. Log in to push.")
    else:
        print(f"Pushing to HuggingFace Hub at {repo_id}...")
        hf_dataset.push_to_hub(repo_id, token=HF_TOKEN, private=False)
        print("Push complete!")

if __name__ == "__main__":
    my_repo = "Riotokyo/Indian_TTS_60m"
    build_and_push_dataset(repo_id=my_repo)

