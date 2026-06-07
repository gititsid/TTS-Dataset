import os
import yt_dlp
from pydub import AudioSegment

# Setup directories
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
RAW_DIR = os.path.join(DATA_DIR, "raw")
WAV_DIR = os.path.join(DATA_DIR, "wav")

os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(WAV_DIR, exist_ok=True)

def download_and_convert(video_url, output_filename):
    """
    Downloads audio from a YouTube video and converts it to a 16kHz Mono WAV file.
    """
    print(f"Downloading {video_url}...")
    
    raw_output_path = os.path.join(RAW_DIR, output_filename)
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': raw_output_path + '.%(ext)s',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'quiet': False
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([video_url])
        
        mp3_path = raw_output_path + ".mp3"
        
        print(f"Converting to 16kHz Mono WAV: {output_filename}.wav")
        wav_path = os.path.join(WAV_DIR, output_filename + ".wav")
        
        audio = AudioSegment.from_file(mp3_path)
        # Convert to single channel (mono) and 16000 Hz frame rate
        audio = audio.set_channels(1).set_frame_rate(16000)
        audio.export(wav_path, format="wav")
        
        # Cleanup the mp3 to save space
        os.remove(mp3_path)
        print(f"Saved to {wav_path}\n")
        return wav_path
    
    except Exception as e:
        print(f"Failed to process {video_url}: {e}")
        return None

if __name__ == "__main__":
    # Add your selected YouTube URLs here once you have found good sources.
    # Target: Clear, single speaker, no background music, studio mic.
    
    SOURCES = {
        "english_1": "https://www.youtube.com/watch?v=Jqo1BM0TfBY",
        "english_2": "https://www.youtube.com/watch?v=C17Lc1TrgbM",
        "hindi_1": "https://www.youtube.com/watch?v=cobO2_HaxrM",
        "hindi_2": "https://www.youtube.com/watch?v=vyfRrgZKtsQ"
    }

    print("Please populate the SOURCES dictionary with actual YouTube URLs.")
    for name, url in SOURCES.items():
        download_and_convert(url, name)
