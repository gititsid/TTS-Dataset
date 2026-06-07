import os
import glob
import json
import gradio as gr

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
PROCESSED_DIR = os.path.join(DATA_DIR, "processed")

def get_unreviewed_files():
    files = glob.glob(os.path.join(PROCESSED_DIR, "*.json"))
    unreviewed = []
    for f in files:
        with open(f, 'r', encoding='utf-8') as file:
            data = json.load(file)
            if not data.get("reviewed", False) and not data.get("rejected", False):
                unreviewed.append((f, data))
    return unreviewed

def load_next():
    unreviewed = get_unreviewed_files()
    if not unreviewed:
        return None, "No more files to review! Great job.", "Neutral", "", "0/0"
    
    file_path, data = unreviewed[0]
    total_left = len(unreviewed)
    
    # --- CLEAN THE LLM OUTPUT ---
    raw_emotion = data.get("emotion", "neutral").lower()
    
    # Strip out "emotion:" prefix, extra spaces, and punctuation
    clean_emotion = raw_emotion.replace("emotion:", "").replace("emotion", "").strip(" .\"'[]\n").capitalize()
    
    # List of valid Dropdown choices
    valid_choices = ["Happy", "Sad", "Angry", "Excited", "Neutral", "Formal", "Casual", "Whisper", "Narrative"]
    
    # Fallback to Neutral if the LLM output was complete garbage
    if clean_emotion not in valid_choices:
        clean_emotion = "Neutral"
        
    status_text = f"Items left to review: {total_left}"
    return data["file_path"], data["text"], clean_emotion, file_path, status_text

def save_and_next(file_path_meta, edited_text, edited_emotion, action):
    if not file_path_meta or not os.path.exists(file_path_meta):
        return load_next()
        
    with open(file_path_meta, 'r', encoding='utf-8') as file:
        data = json.load(file)
        
    if action == "approve":
        data["text"] = edited_text
        data["emotion"] = edited_emotion.lower()
        data["reviewed"] = True
        data["rejected"] = False
    elif action == "reject":
        data["reviewed"] = True
        data["rejected"] = True
        
    with open(file_path_meta, 'w', encoding='utf-8') as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        
    return load_next()

with gr.Blocks(title="TTS Data Curation") as demo:
    gr.Markdown("# TTS Dataset Curation UI")
    gr.Markdown("Listen to the audio chunk, verify or correct the transcription, update the emotion tag, and Approve or Reject the chunk.")
    
    with gr.Row():
        audio_player = gr.Audio(type="filepath", label="Audio Chunk", interactive=False)
        
    with gr.Row():
        text_input = gr.Textbox(label="Transcription (Edit to correct errors)", lines=5)
    
    with gr.Row():
        emotion_dropdown = gr.Dropdown(
            choices=["Happy", "Sad", "Angry", "Excited", "Neutral", "Formal"],
            label="Emotion/Style Tag"
        )
        
    with gr.Row():
        approve_btn = gr.Button("Approve ✓", variant="primary")
        reject_btn = gr.Button("Reject ✗ (Bad audio/music/etc)", variant="stop")
        
    # Hidden state to keep track of which json file we are editing
    current_meta_file = gr.State("")
    status_msg = gr.Markdown("Loading...")

    def handle_approve(meta_file, text, emotion):
        return save_and_next(meta_file, text, emotion, "approve")
        
    def handle_reject(meta_file, text, emotion):
        return save_and_next(meta_file, text, emotion, "reject")

    approve_btn.click(
        fn=handle_approve,
        inputs=[current_meta_file, text_input, emotion_dropdown],
        outputs=[audio_player, text_input, emotion_dropdown, current_meta_file, status_msg]
    )
    
    reject_btn.click(
        fn=handle_reject,
        inputs=[current_meta_file, text_input, emotion_dropdown],
        outputs=[audio_player, text_input, emotion_dropdown, current_meta_file, status_msg]
    )

    demo.load(
        fn=load_next,
        outputs=[audio_player, text_input, emotion_dropdown, current_meta_file, status_msg]
    )

if __name__ == "__main__":
    # Added allowed_paths so Gradio can serve the wav files from the data folder
    demo.launch(
        inbrowser=True, 
        allowed_paths=[DATA_DIR]
    )
