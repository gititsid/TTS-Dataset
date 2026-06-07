import os
import glob
import json

# Define the exact paths based on your project structure
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
PROCESSED_DIR = os.path.join(DATA_DIR, "processed")

# Comprehensive mapping dictionary
# Maps the Hindi tags you found (plus a few extra likely ones) to your strict English taxonomy
HINDI_TO_ENGLISH_MAP = {
    "औपचारिक": "formal",
    "प्रसन्न": "happy",
    "खुश": "happy",       # fallback
    "उत्साहित": "excited",
    "अनौपचारिक": "casual",
    "तटस्थ": "neutral",
    "तटस्थ (neutral)": "neutral",
    "सामान्य": "neutral", # fallback
    "दुखी": "sad",
    "दुखद": "sad",
    "क्रोधित": "angry",   # fallback
    "गुस्सा": "angry"     # fallback
}

def fix_hindi_emotions():
    json_files = glob.glob(os.path.join(PROCESSED_DIR, "*.json"))
    
    if not json_files:
        print(f"No JSON files found in {PROCESSED_DIR}.")
        return

    updated_count = 0
    skipped_count = 0
    unmapped_tags = set()

    print(f"Scanning {len(json_files)} files for Hindi emotion tags...")

    for filepath in json_files:
        with open(filepath, 'r', encoding='utf-8') as file:
            try:
                data = json.load(file)
            except json.JSONDecodeError:
                print(f"Error reading {filepath}. Skipping.")
                continue
                
        current_emotion = data.get("emotion", "").strip()
        
        # Check if the current emotion matches any key in our dictionary
        if current_emotion in HINDI_TO_ENGLISH_MAP:
            english_translation = HINDI_TO_ENGLISH_MAP[current_emotion]
            
            # Update the dictionary
            data["emotion"] = english_translation
            
            # Write it back to the JSON file
            with open(filepath, 'w', encoding='utf-8') as file:
                json.dump(data, file, ensure_ascii=False, indent=2)
                
            updated_count += 1
            print(f"Updated: {os.path.basename(filepath)} | '{current_emotion}' -> '{english_translation}'")
            
        else:
            skipped_count += 1
            # If it's not in the map and not already in our English taxonomy, log it
            valid_english_tags = ["happy", "sad", "angry", "excited", "neutral", "formal", "casual"]
            if current_emotion.lower() not in valid_english_tags:
                unmapped_tags.add(current_emotion)

    print("\n--- Migration Complete ---")
    print(f"Files updated: {updated_count}")
    print(f"Files skipped (already English or unmapped): {skipped_count}")
    
    if unmapped_tags:
        print("\nWarning: Found these unknown tags that were NOT mapped:")
        for tag in unmapped_tags:
            print(f" - {tag}")
        print("You can add these to the HINDI_TO_ENGLISH_MAP dictionary and run the script again.")

if __name__ == "__main__":
    fix_hindi_emotions()