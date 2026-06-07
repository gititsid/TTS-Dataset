# TTS Dataset Curation Report

**Target:** 60 Minutes (30m Indian English, 30m Hindi)

### 1. What was Built and How the Pipeline Works

I developed an end-to-end automated ingestion pipeline coupled with a human-in-the-loop (HITL) manual curation system. The architecture is modular and highly fault-tolerant:

* **Ingestion (`yt-dlp` & `pydub`):** Extracts targeted YouTube audio and standardizes it to 16kHz Mono WAV formats.
* **ASR & Diarization (Sarvam `saaras:v3`):** Processes full-length audio via the Batch API. The script isolates speakers using `speaker_id` timestamps and groups contiguous single-speaker utterances into manageable chunks.
* **Emotion Tagging (Sarvam-105b):** Passes the transcribed chunks through the chat completions endpoint with a strict prompt structure to classify semantic emotion.
* **HITL Curation (Gradio):** A custom local web UI that allows the reviewer to listen to audio, edit transcriptions, override emotion tags, and approve/reject chunks.
* **Deployment:** An automated build script that compiles approved JSON metadata and pushes the structured dataset directly to the Hugging Face Hub.

### 2. Iterations to Improve Data Quality

* **Chunking Strategy Pivot:** Initially attempted purely acoustic silence-based chunking. This failed to separate speakers. I rewrote the pipeline to chunk based entirely on the ASR’s diarized timestamps, drastically reducing cross-talk.
* **API Fault Tolerance:** The LLM tagging step frequently encountered rate limits. I implemented an exponential backoff retry mechanism (1s, 2s, 4s) to ensure zero data loss during high-volume batch processing.
Here is the rewritten section, incorporating the cost-saving context while maintaining the professional, engineering-focused tone of your report:

* **Taxonomy Standardization & Cost Optimization:** The LLM initially generated localized Hindi emotion tags (e.g., "प्रसन्न", "उदासीन") for Hindi chunks. Rather than re-running the API and burning unnecessary credits to fix the existing JSON files, I wrote a local dictionary mapping script to overwrite the tags retroactively (e.g., mapping "प्रसन्न" to "happy"). For all subsequent pipeline runs, I enforced a strict English-only output via prompt engineering. This dual approach preserved categorical integrity across the entire dataset without incurring additional API costs.
* **UI Resiliency & Navigation:** Upgraded the Gradio curation UI from a one-way queue to an index-based gallery. Added real-time string cleaning to handle LLM format hallucinations (e.g., scrubbing `"Emotion: neutral"` down to `"Neutral"`).

### 3. What Worked and What Didn't

* **What Worked:** Sarvam’s `saaras:v3` diarization proved highly accurate for boundary detection. The dual-layer approach (automated programmatic slicing followed by strict manual UI curation) was highly effective at achieving zero-contamination data.
* **What Didn't:** Relying purely on the LLM to format its JSON output reliably. It occasionally included prefixes or stray punctuation, which would crash strict UI dropdowns without middleware sanitization. Additionally, diarization still struggled with simultaneous cross-talk (e.g., people laughing over each other), validating the need for the manual "Reject" button.

### 4. Quality Observations and Decisions Made

* **Source Audio Pre-Filtering:** Decided to avoid conversational podcasts or vlogs entirely. I targeted monologues, solo lectures, and audiobooks to mechanically minimize the chance of cross-talk before the audio even reached the API.
* **Rejection Rigor over Volume:** During manual QA, I made the decision to aggressively reject chunks that contained any background bleed, music, or slight speaker overlap. I prioritized strict single-speaker fidelity over total dataset volume.
* **Language-Agnostic Tagging:** Maintained a rigid 6-tag emotion taxonomy ([Happy, Sad, Angry, Excited, Neutral, Formal]) across both languages to ensure the final Hugging Face dataset could easily support cross-lingual model conditioning.

### 5. What I'd Improve Given More Time

* **Acoustic Emotion Detection:** The current pipeline relies on semantic LLM tagging (text-based). Given more time, I would integrate an acoustic model (like HuBERT) to classify the actual prosody and tone of the audio file to catch cases where the text is neutral but the speaker is laughing.
* **Automated SNR Filtering:** Implement programmatic Signal-to-Noise Ratio (SNR) calculations during the chunking phase to automatically discard files with high background noise, saving manual review time.
* **TTS-Optimized Slicing:** Further refine the chunking algorithm to target a strict 3–15 second duration bracket. Standard TTS architectures struggle with alignment on long contiguous segments, so tighter chunks reduce the risk of out-of-memory (OOM) errors during downstream model training.