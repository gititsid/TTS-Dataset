import os
import glob
import json
import gradio as gr

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
PROCESSED_DIR = os.path.join(DATA_DIR, "processed")

def get_reviewed_files():
    """Fetches all files that have already been reviewed, sorted for consistent navigation."""
    files = glob.glob(os.path.join(PROCESSED_DIR, "*.json"))
    files.sort() # Ensure consistent order when navigating
    
    reviewed = []
    for f in files:
        with open(f, 'r', encoding='utf-8') as file:
            data = json.load(file)
            # Only grab files that have been reviewed (either approved or rejected)
            if data.get("reviewed", False):
                reviewed.append((f, data))
    return reviewed

def load_item(idx):
    """Loads a specific file based on the current index."""
    reviewed = get_reviewed_files()
    
    if not reviewed:
        return (
            gr.update(value=None, label="No Files Found"), 
            "", "Neutral", "", "No reviewed files found.", "N/A", 0
        )
        
    # Boundary checks for the index
    if idx >= len(reviewed):
        idx = len(reviewed) - 1
    elif idx < 0:
        idx = 0
        
    file_path, data = reviewed[idx]
    total = len(reviewed)
    
    # Clean the LLM output (same logic as before)
    raw_emotion = data.get("emotion", "neutral").lower()
    clean_emotion = raw_emotion.replace("emotion:", "").replace("emotion", "").strip(" .\"'[]\n").capitalize()
    
    valid_choices = ["Happy", "Sad", "Angry", "Excited", "Neutral", "Formal", "Casual", "Whisper", "Narrative"]
    if clean_emotion not in valid_choices:
        clean_emotion = "Neutral"
        
    status_text = f"Reviewing Item: {idx + 1} of {total}"
    
    # Show the user what they previously decided for this file
    current_status = "🔴 CURRENTLY REJECTED" if data.get("rejected") else "🟢 CURRENTLY APPROVED"
    
    # Extract just the filename for the audio player label
    wav_path = data.get("file_path", "")
    filename = os.path.basename(wav_path) if wav_path else "Unknown Audio"
    
    return (
        gr.update(value=wav_path, label=filename), # Dynamically updates the label to the filename
        data.get("text", ""),
        clean_emotion,
        file_path,
        status_text,
        current_status,
        idx
    )

def update_and_navigate(idx, file_path_meta, edited_text, edited_emotion, action):
    """Saves any changes and moves to the next/prev item depending on the action."""
    if file_path_meta and os.path.exists(file_path_meta):
        with open(file_path_meta, 'r', encoding='utf-8') as file:
            data = json.load(file)
            
        # Only save if an explicit approve/reject button was pressed
        if action in ["approve", "reject"]:
            data["text"] = edited_text
            data["emotion"] = edited_emotion.lower()
            
            if action == "approve":
                data["rejected"] = False
            elif action == "reject":
                data["rejected"] = True
                
            with open(file_path_meta, 'w', encoding='utf-8') as file:
                json.dump(data, file, ensure_ascii=False, indent=2)
                
    # Determine navigation direction
    next_idx = idx + 1 if action != "prev" else idx - 1
    return load_item(next_idx)

# --- UI BUILDER ---
with gr.Blocks(title="Revisit Curated Data") as demo:
    gr.Markdown("# 🔄 Revisit Curated Dataset")
    gr.Markdown("Navigate through your already-reviewed files. You can change their text, emotion, or approval status.")
    
    with gr.Row():
        current_status_msg = gr.Markdown("### Status: Loading...")
        status_msg = gr.Markdown("Position: Loading...")
        
    with gr.Row():
        audio_player = gr.Audio(type="filepath", interactive=False) # Label will be set dynamically
        
    with gr.Row():
        text_input = gr.Textbox(label="Transcription (Edit to correct errors)", lines=5)
    
    with gr.Row():
        emotion_dropdown = gr.Dropdown(
            choices=["Happy", "Sad", "Angry", "Excited", "Neutral", "Formal", "Casual", "Whisper", "Narrative"],
            label="Emotion/Style Tag"
        )
        
    with gr.Row():
        prev_btn = gr.Button("⬅️ Previous", variant="secondary")
        approve_btn = gr.Button("Update to Approved ✓", variant="primary")
        reject_btn = gr.Button("Update to Rejected ✗", variant="stop")
        next_btn = gr.Button("Skip Next ➡️", variant="secondary")
        
    # State variables
    current_meta_file = gr.State("")
    current_index = gr.State(0)

    # Component outputs grouped for convenience
    outputs_list = [audio_player, text_input, emotion_dropdown, current_meta_file, status_msg, current_status_msg, current_index]

    # Button click events
    prev_btn.click(fn=lambda idx, meta, txt, emo: update_and_navigate(idx, meta, txt, emo, "prev"),
                   inputs=[current_index, current_meta_file, text_input, emotion_dropdown], outputs=outputs_list)
                   
    next_btn.click(fn=lambda idx, meta, txt, emo: update_and_navigate(idx, meta, txt, emo, "next"),
                   inputs=[current_index, current_meta_file, text_input, emotion_dropdown], outputs=outputs_list)

    approve_btn.click(fn=lambda idx, meta, txt, emo: update_and_navigate(idx, meta, txt, emo, "approve"),
                      inputs=[current_index, current_meta_file, text_input, emotion_dropdown], outputs=outputs_list)
    
    reject_btn.click(fn=lambda idx, meta, txt, emo: update_and_navigate(idx, meta, txt, emo, "reject"),
                     inputs=[current_index, current_meta_file, text_input, emotion_dropdown], outputs=outputs_list)

    # Initial load
    demo.load(fn=load_item, inputs=[current_index], outputs=outputs_list)

if __name__ == "__main__":
    demo.launch(
        inbrowser=True, 
        allowed_paths=[DATA_DIR]
    )