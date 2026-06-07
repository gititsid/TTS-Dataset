import os
import json
from pydub import AudioSegment
from tqdm import tqdm
from sarvamai import SarvamAI
from dotenv import load_dotenv

load_dotenv()
SARVAM_API_KEY = os.getenv("SARVAM_API_KEY")

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
WAV_DIR = os.path.join(DATA_DIR, "wav")
CHUNKS_DIR = os.path.join(DATA_DIR, "chunks")
BATCH_OUT_DIR = os.path.join(DATA_DIR, "batch_outputs")

os.makedirs(CHUNKS_DIR, exist_ok=True)
os.makedirs(BATCH_OUT_DIR, exist_ok=True)

TARGET_MIN_LEN = 25 * 1000  # 25 seconds
TARGET_MAX_LEN = 60 * 1000  # 60 seconds

def process_batch_job(wav_path, basename):
    """
    Creates a batch STT job with Sarvam to get diatized transcripts.
    """
    client = SarvamAI(api_subscription_key=SARVAM_API_KEY)
    
    print(f"Creating job for {basename}...")
    job = client.speech_to_text_job.create_job(
        model="saaras:v3",
        mode="transcribe",
        language_code="unknown",
        with_diarization=True
    )
    
    print(f"Uploading {wav_path}...")
    job.upload_files(file_paths=[wav_path])
    job.start()
    
    print(f"Processing {basename}... (This may take several minutes)")
    job.wait_until_complete()
    
    file_results = job.get_file_results()
    if file_results.get('successful'):
        out_d = os.path.join(BATCH_OUT_DIR, basename)
        os.makedirs(out_d, exist_ok=True)
        job.download_outputs(output_dir=out_d)
        
        # Find the downloaded json file in the output directory
        downloaded_files = [f for f in os.listdir(out_d) if f.endswith('.json')]
        if downloaded_files:
            src_json = os.path.join(out_d, downloaded_files[0])
            dst_json = os.path.join(BATCH_OUT_DIR, f"{basename}.json")
            os.rename(src_json, dst_json)
        else:
            print("Could not find the downloaded JSON output.")
    else:
        print(f"Job Failed: {file_results.get('failed')}")

def export_chunk(audio, entries, speaker_id, basename, index):
    start_sec = entries[0]['start_time_seconds']
    end_sec = entries[-1]['end_time_seconds']
    
    text = " ".join([e['transcript'].strip() for e in entries])
    
    sliced = audio[int(start_sec * 1000) : int(end_sec * 1000)]
    
    out_wav = os.path.join(CHUNKS_DIR, f"{basename}_spk{speaker_id}_{index:03d}.wav")
    sliced.export(out_wav, format="wav")
    
    out_txt = os.path.join(CHUNKS_DIR, f"{basename}_spk{speaker_id}_{index:03d}.txt")
    with open(out_txt, "w", encoding='utf-8') as f:
        f.write(text)

def group_and_chunk_audio(wav_path, json_path, basename):
    """
    Parses diarized timestamps to keep speakers separate and group them into 30-60s chunks.
    """
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    diarized = data.get("diarized_transcript", {})
    entries = diarized.get("entries", [])
    
    if not entries:
        print(f"No diarized entries found for {basename}. Fallback needed.")
        return
        
    print(f"Loading {wav_path} ...")
    audio = AudioSegment.from_file(wav_path, format="wav")
    
    # Group contiguous blocks by speaker
    current_speaker = None
    current_group = []
    groups = []
    
    for entry in entries:
        spk = entry.get("speaker_id", "Unknown")
        if spk == current_speaker:
            current_group.append(entry)
        else:
            if current_group:
                groups.append(current_group)
            current_group = [entry]
            current_speaker = spk
            
    if current_group:
        groups.append(current_group)
        
    chunk_index = 0
    exported_count = 0
    
    # Process each contiguous speaker group
    for g in tqdm(groups, desc=f"Processing speaker blocks for {basename}"):
        spk = g[0].get('speaker_id', 'Unknown')
        sub_group = []
        sub_group_dur = 0
        
        for entry in g:
            start = entry['start_time_seconds']
            end = entry['end_time_seconds']
            dur = end - start
            
            # If adding this exceeds max length, export what we have if it meets min length
            if sub_group_dur + dur > (TARGET_MAX_LEN / 1000.0):
                if sub_group_dur >= (TARGET_MIN_LEN / 1000.0):
                    export_chunk(audio, sub_group, spk, basename, chunk_index)
                    chunk_index += 1
                    exported_count += 1
                sub_group = [entry]
                sub_group_dur = dur
            else:
                sub_group.append(entry)
                sub_group_dur += dur
                
        # Export the remainder if it's within bounds
        if sub_group_dur >= (TARGET_MIN_LEN / 1000.0) and sub_group_dur <= (TARGET_MAX_LEN / 1000.0):
            export_chunk(audio, sub_group, spk, basename, chunk_index)
            chunk_index += 1
            exported_count += 1
            
    print(f"Successfully generated {exported_count} clean chunks for {basename}.")

if __name__ == "__main__":
    if not SARVAM_API_KEY:
        print("SARVAM_API_KEY missing in .env")
        exit(1)
        
    if not os.path.exists(WAV_DIR):
        print("No wav directory found. Please run 01_download_youtube.py first.")
        exit(0)
        
    for f in os.listdir(WAV_DIR):
        if f.endswith(".wav"):
            wav_path = os.path.join(WAV_DIR, f)
            basename = os.path.splitext(f)[0]
            
            json_path = os.path.join(BATCH_OUT_DIR, f"{basename}.json")
            if not os.path.exists(json_path):
                process_batch_job(wav_path, basename)
                
            if os.path.exists(json_path):
                group_and_chunk_audio(wav_path, json_path, basename)
