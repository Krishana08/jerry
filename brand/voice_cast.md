# Locked Character Voice Cast (`Secretive History`)

**Locked Date:** 2026-12-16  
**Primary Free Offline Engine:** `kokoro-onnx` (`Kokoro-82M`, CPU ONNX)  
**Machine-Readable Config:** [voice_cast.json](./voice_cast.json)

> **Rule:** **Cleopatra VII (Vespera)** MUST use the exact locked Kokoro blend below across **all** episodes so her voice identity never drifts.

## Permanent Cast Profiles

| Character | Role | Locked Kokoro-82M Blend | Speed | Fallback (`edge-tts`) |
|---|---|---|---|---|
| **CLEOPATRA VII (VESPERA)** | Lead + 1st-Person Internal Monologue | **`60% bf_emma + 40% af_bella`** | `0.96` (`0.94` monologue / `0.98` dialogue) | `en-GB-SoniaNeural` (`-3%`, `-2Hz`) |
| **KING PHILIP II** | King of Macedon | `100% am_adam` | `0.93` | `en-US-ChristopherNeural` (`-5%`, `-6Hz`) |
| **QUEEN OLYMPIAS** | Epirote Queen | `65% bf_isabella + 35% af_sarah` | `0.92` | `en-US-AriaNeural` (`-5%`, `-5Hz`) |
| **PRINCE / KING ALEXANDER** | 20-Year-Old Heir | `55% bm_george + 45% am_michael` | `1.02` | `en-GB-RyanNeural` (`+1%`, `+0Hz`) |
| **CLEOPATRA EURYDICE** | Philip's 7th Wife | `100% af_nicole` | `0.98` | `en-GB-LibbyNeural` (`-1%`, `+1Hz`) |
| **PRINCESS CLEOPATRA** | Philip's Daughter | `100% af_sky` | `1.00` | `en-US-JennyNeural` (`+0%`, `+2Hz`) |
| **PAUSANIAS** | Bodyguard Assassin | `100% bm_lewis` | `0.98` | `en-US-EricNeural` (`-2%`, `-6Hz`) |

## Model Setup Note (Free Download)
Place `kokoro-v1.0.onnx` and `voices-v1.0.bin` from `thewh1teagle/kokoro-onnx` (`model-files-v1.0`) in `tools/models/kokoro/`.
