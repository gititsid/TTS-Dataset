import os
import glob
import json
import wave
import contextlib

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
CHUNKS_DIR = os.path.join(DATA_DIR, "chunks")
PROCESSED_DIR = os.path.join(DATA_DIR, "processed")

def get_wav_duration(file_path):
    """Calculates the exact duration of a .wav file in seconds."""
    try:
        with contextlib.closing(wave.open(file_path, 'r')) as f:
            frames = f.getnframes()
            rate = f.getframerate()
            duration = frames / float(rate)
            return duration
    except Exception as e:
        print(f"Error reading audio header for {file_path}: {e}")
        return 0.0

def calculate_dataset_progress():
    print("Calculating dataset durations...\n")

    # 1. Calculate Raw Chunks (Everything cut by your pipeline)
    all_wavs = glob.glob(os.path.join(CHUNKS_DIR, "*.wav"))
    raw_total_seconds = sum(get_wav_duration(wav) for wav in all_wavs)
    
    # 2. Calculate Approved/Curated Chunks (Ready for HuggingFace)
    processed_jsons = glob.glob(os.path.join(PROCESSED_DIR, "*.json"))
    approved_seconds = 0.0
    approved_count = 0
    rejected_count = 0
    pending_count = 0

    for json_file in processed_jsons:
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            if data.get("reviewed"):
                if data.get("rejected"):
                    rejected_count += 1
                else:
                    approved_count += 1
                    wav_path = data.get("file_path")
                    if wav_path and os.path.exists(wav_path):
                        approved_seconds += get_wav_duration(wav_path)
            else:
                pending_count += 1
                
        except Exception as e:
            print(f"Could not read {json_file}: {e}")

    # --- Print the Report ---
    print("="*40)
    print("📊 DATASET PIPELINE PROGRESS")
    print("="*40)
    
    print(f"\n📂 RAW CHUNKS (Unfiltered):")
    print(f"  Total Files: {len(all_wavs)}")
    print(f"  Total Duration: {raw_total_seconds / 60:.2f} minutes")

    print(f"\n✅ CURATED DATASET (Approved for training):")
    print(f"  Approved Files: {approved_count}")
    print(f"  Current Duration: {approved_seconds / 60:.2f} minutes")
    print(f"  Goal Progress: {(approved_seconds / 60) / 60.0 * 100:.1f}% of 60 mins")
    
    print(f"\n⏳ QUEUE STATUS:")
    print(f"  Rejected Files: {rejected_count}")
    print(f"  Pending Review: {pending_count}")
    print("="*40)

if __name__ == "__main__":
    calculate_dataset_progress()