# Local prototype speech attribution

The prototype can use the existing installed Piper runtime (`piper-tts`, GPL-3.0; https://github.com/OHF-Voice/piper1-gpl). Its runtime code is not copied into this application. Keep runtime licensing separate from voice-model and dataset licensing when preparing a distributed product.

French voice: `fr_FR-siwis-medium`, from https://huggingface.co/rhasspy/piper-voices/tree/613b6e5ad36ddca4e70e171957291483dc244d9f/fr/fr_FR/siwis/medium

Model-card provenance: https://huggingface.co/rhasspy/piper-voices/blob/613b6e5ad36ddca4e70e171957291483dc244d9f/fr/fr_FR/siwis/medium/MODEL_CARD

The model card identifies the SIWIS French dataset (https://datashare.is.ed.ac.uk/handle/10283/2353), licensed CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/), and fine-tuning from the U.S. English hifi_tts_92 base model (Cori Samuel, Hi-Fi TTS reader 92). Model publisher: rhasspy / Piper voice contributors. The downloaded model card and checksum manifest are retained beside the ignored local model files. No model weights are checked into this repository.

Speech is synthetically generated from interview questions; it is not a recording of Louis Mono and is not his cloned voice. Listening exports resample the generated audio and arrange it with selected answer takes. They are not mastered releases.
