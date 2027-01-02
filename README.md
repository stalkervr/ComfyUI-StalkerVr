# ComfyUI-StalkerVr

A versatile collection of custom nodes for ComfyUI, designed to streamline complex workflows and enhance productivity. This package provides a structured toolkit for asset management, model handling, and batch processing, featuring centralized configuration and intelligent logging. Built with modularity in mind, it serves as a scalable foundation for efficient and maintainable ComfyUI workflows.

## 📦 Installation

### Method 1: Via ComfyUI-Manager (Recommended)
1. Open **ComfyUI-Manager** in your ComfyUI interface.
2. Click **Install via Git URL**.
3. Paste the repository URL: `https://github.com/stalkervr/ComfyUI-StalkerVr.git`
4. Click **Install** and restart ComfyUI.

### Method 2: Manual Installation
1. Open your terminal or command prompt.
2. Navigate to your ComfyUI custom nodes directory:
   ```bash
   cd path/to/ComfyUI/custom_nodes
   ```
3. Clone the repository:
   ```bash
   git clone https://github.com/stalkervr/ComfyUI-StalkerVr.git
   ```
4. Install dependencies:
   ```bash
   cd ComfyUI-StalkerVr
   pip install -r requirements.txt
   ```
5. Restart ComfyUI to apply changes.

---

---

## 📁 LLM Model Directories

The `LlamaCppTextGenerator` node supports scanning multiple folders for GGUF models. Configure your model paths in `config/config.yaml`:

```yaml
llm:
  system_prompts_path: "data/llm/system_instruction"
  models_path:
    - "/mnt/ai/ComfyUI/models/LLM"       # Absolute path (e.g., main ComfyUI models)
    - "/home/user/.lmstudio/models"       # Absolute path (e.g., external collection)
    - "models/llm"                        # Relative to extension root
```

### How It Works
- **Recursive scanning**: All subdirectories are traversed automatically.
- **Priority order**: If two folders contain models with the same relative path, the **first one in the list wins**.
- **Path types**:
  - **Absolute paths** (start with `/`) — used as-is.
  - **Relative paths** — resolved from the extension's root directory.

### Recommended Folder Structure

Place the main model and its vision projector (mmproj) in the **same folder** for automatic pairing:

```
models/LLM/
├── HauhauCS/
│   ├── Gemma-4-E4B-Uncensored/
│   │   ├── Gemma-4-E4B-Uncensored-Q8_K_P.gguf       ← main (shown in dropdown)
│   │   └── mmproj-Gemma-4-E4B-f16.gguf              ← auto-detected (hidden)
│   └── Qwen3.5-9B-Uncensored/
│       ├── Qwen3.5-9B-Uncensored-Q5_K_M.gguf
│       └── mmproj-Qwen3.5-9B-f16.gguf
```

### Auto-Detection Rules
- **mmproj files** (containing `mmproj`, `vision`, or `clip` in the filename) are **hidden** from the model dropdown.
- When you select a main model, the node automatically searches for its mmproj in the same folder with this priority:
  1. Files containing `mmproj`
  2. Files containing `vision` or `clip`
- If no mmproj is found, the node falls back to **text-only mode** (image inputs are ignored with a warning).

> 💡 **Tip**: You can mix ComfyUI's default `models/LLM/` with external collections (LM Studio, personal archives) — just add each root path to the `models_path` list.

---

---

### 🔹 Load Diffusion Model
Loads a diffusion model from `models/diffusion_models` the same way the standard **Load Diffusion Model** node does, and adds a second output containing the file name of the loaded model so it can be reused by path, metadata and watermark nodes. Registered as `DiffusionModelLoader` under `🎯 Stalkervr/Loaders`, so the standard node stays available and both can be told apart in the node search.

#### ✨ Key Features
- **Host-Identical Loading:** Reads the model list from the ComfyUI `diffusion_models` folder and calls the same host loader, so loading and caching behavior match the standard node.
- **Model Name Output:** Returns only the file name, without the folder part: selecting `qwen/z_image_turbo_bf16.safetensors` outputs `z_image_turbo_bf16.safetensors`.
- **Precision Control:** `weight_dtype` offers `default`, `fp8_e4m3fn`, `fp8_e4m3fn_fast` and `fp8_e5m2`, identical to the standard node (advanced widget).
- **Explicit Errors:** A missing model file raises an error instead of producing an empty output.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `unet_name` | COMBO | Diffusion model file from `models/diffusion_models/` (subfolders included). |
| `weight_dtype` | COMBO | `default` (Default), `fp8_e4m3fn`, `fp8_e4m3fn_fast`, `fp8_e5m2`. Marked as an advanced widget. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `model` | MODEL | Loaded diffusion model, compatible with any standard `MODEL` input. |
| `model_name` | STRING | File name of the loaded model without the folder part (for example `z_image_turbo_bf16.safetensors`). |

---

### 🔹 Load CLIP
Loads a text encoder from `models/text_encoders` the same way the standard **Load CLIP** node does, and adds a second output containing the file name of the loaded encoder so it can be reused by path, metadata and watermark nodes. Registered as `TextEncoderLoader` under `🎯 Stalkervr/Loaders`, so the standard node stays available and both can be told apart in the node search.

#### ✨ Key Features
- **Host-Identical Loading:** Reads the `text_encoders` folder list and calls the same host loader with the host embeddings folders, so loading behavior matches the standard node.
- **Encoder Name Output:** Returns only the file name, without the folder part: selecting `qwen/qwen_3_4b.safetensors` outputs `qwen_3_4b.safetensors`.
- **Version-Proof Type List:** The `type` options are read from the host `comfy.sd.CLIPType` enum at runtime, so new encoder types appear after a ComfyUI update without editing this node.
- **Device Control:** `device` offers `default` and `cpu`, identical to the standard node (advanced widget).
- **Explicit Errors:** A missing encoder file raises an error instead of producing an empty output.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `clip_name` | COMBO | Encoder file from `models/text_encoders/` (subfolders included). |
| `type` | COMBO | Encoder family taken from the host enum: `stable_diffusion` (Default), `wan`, `qwen_image`, `flux2`, ... |
| `device` | COMBO | `default` (Default) or `cpu`. Marked as an advanced widget. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `clip` | CLIP | Loaded text encoder, compatible with any standard `CLIP` input. |
| `clip_name` | STRING | File name of the loaded encoder without the folder part (for example `qwen_3_4b.safetensors`). |

---

### 🔹 Load VAE
Loads a VAE from `models/vae` the same way the standard **Load VAE** node does, and adds a second output containing the file name of the loaded VAE so it can be reused by path, metadata and watermark nodes. Registered as `VAEModelLoader` under `🎯 Stalkervr/Loaders`, so the standard node stays available and both can be told apart in the node search.

#### ✨ Key Features
- **Host-Identical Loading:** Reads the `vae` folder list, loads the state dict with the host torch loader and builds the VAE through the host `comfy.sd.VAE`, so loading behavior matches the standard node.
- **VAE Name Output:** Returns only the file name, without the folder part: selecting `flux/ae.safetensors` outputs `ae.safetensors`.
- **Invalid File Detection:** Reuses the host validity check, so an empty or checkpoint-derived VAE raises an error instead of failing later in the sampling stage.
- **Explicit Errors:** A missing VAE file raises an error instead of producing an empty output.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `vae_name` | COMBO | VAE file from `models/vae/` (subfolders included). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `vae` | VAE | Loaded VAE, compatible with any standard `VAE` input. |
| `vae_name` | STRING | File name of the loaded VAE without the folder part (for example `ae.safetensors`). |

---

### 🔹 Lora Select
Selects a LoRA file and packs it with its strength parameter into a container object. Supports chaining via `prev_lora` input to build complex sequences of adapters without modifying the base model yet. Pure container builder — name tracking and logging are delegated to the apply nodes.

#### ✨ Key Features
- **Container-Based Workflow:** Separates LoRA selection from application, allowing reuse of loaded adapters across different models.
- **Chainable Architecture:** Connect multiple instances via `prev_lora` to build ordered stacks of LoRAs with individual strengths.
- **Smart Caching:** Loads each LoRA file only once per session, even when used in multiple chains.
- **Safe Bypass:** Returns the unchanged chain if disabled or set to "None", preserving chain integrity.
- **Pure Data Packing:** No logging or name-string handling — clean separation of responsibilities; reporting is centralized in `LoraApply` / `LoraApplyModelOnly`.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `prev_lora` | LORA_CONTAINER | Previous LoRA chain to extend. Leave empty to start a new chain. |
| `lora_name` | COMBO | LoRA filename to load. Select "None" to skip this node. |
| `strength_model` | FLOAT | Strength value for the LoRA (Default: `1.0`, range `-10.0..10.0`). |
| `enable_lora` | BOOLEAN | Toggle to activate/deactivate this LoRA in the chain (Default: `True`). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `lora` | LORA_CONTAINER | Packed list of LoRA data + parameters (`path`, `data`, `strength`, `name`), ready for apply nodes. |

---

### 🔹 Lora Select Batch
Batch LoRA selector with 5 independent slots in a single node. Each slot has its own name, strength, and enable toggle. All selected LoRAs are merged into one container chain, fully compatible with `LoraSelect` chaining via `prev_lora`.

#### ✨ Key Features
- **5 Independent Slots:** Configure up to five LoRAs in one node instead of stacking multiple `LoraSelect` instances.
- **Per-Slot Control:** Each slot has its own `name` / `strength` / `enable` parameters; disabled or "None" slots are silently skipped.
- **Merged Container:** All active slots are appended to the chain in slot order (1 → 5).
- **Chain-Compatible:** Accepts `prev_lora` to extend an existing chain built by `LoraSelect` or another `LoraSelectBatch`.
- **Per-File Caching:** Individual cache per file path — the same LoRA used in multiple slots is loaded only once.
- **Pure Data Packing:** No logging or name-string handling; reporting is centralized in the apply nodes.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `prev_lora` | LORA_CONTAINER | Previous LoRA chain to extend. Leave empty to start a new chain. |
| `lora_1..5_name` | COMBO | LoRA filename for each slot. Select "None" to skip the slot. |
| `lora_1..5_strength` | FLOAT | Strength value per slot (Default: `1.0`, range `-10.0..10.0`). |
| `lora_1..5_enable` | BOOLEAN | Per-slot activation toggle (Default: `True`). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `lora` | LORA_CONTAINER | Merged chain of previous + newly selected LoRAs, ready for apply nodes. |

---

### 🔹 Lora Apply
Applies a chain of pre-configured LoRA containers to a Model/CLIP pair. Pure technical node that handles weight injection with structured execution reporting. Uses internal base-model caching to prevent duplicate application when parameters change.

#### ✨ Key Features
- **Clean Application:** Always applies the full container to the original base model, preventing accidental double-patching.
- **Structured Logging:** `START` / `DONE` console blocks list every applied LoRA as `name | strength` with total count and status.
- **Applied-LoRA Tracking:** Returns the full list of applied adapters as strings for metadata embedding or file logging.
- **Optional Wiring:** Works without explicit model/clip inputs by remembering the last connected base model.
- **Error Resilience:** Falls back to the unpatched model if application fails, keeping the workflow alive.
- **Batch-Safe:** Designed for dynamic workflows where LoRA configurations change between generations.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `model` | MODEL | Base model to patch. Optional if previously cached. |
| `clip` | CLIP | Base CLIP to patch. Optional if previously cached. |
| `lora` | LORA_CONTAINER | Pre-packed LoRA chain from one or more select nodes. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `MODEL` | MODEL | Model with all LoRAs from the container applied. |
| `CLIP` | CLIP | CLIP with all LoRAs from the container applied. |
| `applied_loras` | `*` (LIST) | List of strings `name \| strength` for every applied LoRA, in application order. |

---

### 🔹 Lora Apply Model Only
Applies a chain of pre-configured LoRA containers to MODEL only, without touching or requiring CLIP. Ideal for workflows where text-encoder modifications are handled separately, or for models that do not rely on standard CLIP conditioning.

#### ✨ Key Features
- **MODEL-Only Patching:** Injects LoRA weights into the model while leaving the text encoder untouched.
- **No CLIP Required:** The `clip` input is completely absent — safe for CLIP-free pipelines.
- **Structured Logging:** `START` / `DONE` console blocks list every applied LoRA as `name \| strength` with total count and status.
- **Applied-LoRA Tracking:** Returns the full list of applied adapters as strings for metadata embedding or file logging.
- **Optional Wiring:** Works without an explicit model input by remembering the last connected base model.
- **Error Resilience:** Falls back to the unpatched model if application fails, keeping the workflow alive.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `model` | MODEL | Base model to patch. Optional if previously cached. |
| `lora` | LORA_CONTAINER | Pre-packed LoRA chain from one or more select nodes. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `MODEL` | MODEL | Model with all LoRAs from the container applied. |
| `applied_loras` | `*` (LIST) | List of strings `name \| strength` for every applied LoRA, in application order. |

---

---

### 🔹 Current Date Time
Returns the current date and time as a formatted string (YYYYMMDD base). Supports cascading precision toggles where enabling seconds automatically enables minutes and hours. Forces execution on every queue cycle for real-time timestamps.

#### ✨ Key Features
- **Real-Time Execution:** Uses `IS_CHANGED = NaN` to generate fresh timestamps on every workflow run.
- **Cascading Precision:** Automatically enables lower units (e.g., seconds → minutes + hours) to maintain valid format structure.
- **Base Format:** Always starts with `YYYYMMDD` for sortable, unambiguous date strings.
- **Zero-Input Design:** Operates independently without requiring upstream connections.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `include_hours` | BOOLEAN | Append hours (HH) to the timestamp (Default: `False`). |
| `include_minutes` | BOOLEAN | Append minutes (MM). Auto-enables hours if toggled (Default: `False`). |
| `include_seconds` | BOOLEAN | Append seconds (SS). Auto-enables hours & minutes if toggled (Default: `False`). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `date_time` | STRING | Formatted timestamp string (e.g., `20260401`, `20260401090534`). |

---

### 🔹 Calculate Frame Count
Computes total frame count for video generation using the formula: `frames = (duration_seconds × fps) + 1`. The +1 offset ensures the starting frame (frame 0) is included in the count.

#### ✨ Key Features
- **Precise Calculation:** Uses integer math for exact frame counts without floating-point errors.
- **Bounded Inputs:** Enforces sensible ranges for duration (1–300s) and fps (12–60) to prevent invalid workflows.
- **Tooltip Guidance:** Inline help text explains each parameter directly in the ComfyUI interface.
- **Zero Dependencies:** Pure logic node with no external libraries or side effects.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `duration_seconds` | INT | Video duration in seconds (range: 1–300, step: 1). |
| `fps` | INT | Frames per second (range: 12–60, step: 4). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `frame_count` | INT | Total number of frames including the starting frame (frame 0). |

---

### 🔹 Switch Any
Conditional routing node with lazy evaluation. Passes through the selected input (`on_true` or `on_false`) based on a boolean condition, evaluating only the active branch to save computation.

#### ✨ Key Features
- **Lazy Evaluation:** Skips processing for the unselected branch, improving workflow performance.
- **Wildcard Support:** Accepts any data type via `*` connectors for maximum flexibility.
- **Zero Overhead Passthrough:** Directly routes selected data without modification or copying.
- **Dynamic Branching:** Ideal for conditional workflows, model swapping, or feature toggles.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `condition` | BOOLEAN | Toggle to select output branch (Default: `False` → `on_false`). |
| `on_true` | * | Wildcard input routed when condition is `True`. |
| `on_false` | * | Wildcard input routed when condition is `False`. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `passthrough` | * | Direct output from the selected branch (`on_true` or `on_false`). |

---

### 🔹 Logger
Enhanced console logger with passthrough functionality, structured log output, and customizable console colors. Accepts wildcard inputs and formats pipeline data for debugging and tracking.

#### ✨ Key Features
- **Wildcard Input:** Accepts any ComfyUI data type via `*` connector.
- **Passthrough Mode:** Outputs the exact same value unchanged for seamless pipeline integration.
- **Custom Console Colors:** Choose from 8 terminal colors for better visual tracking in workflows.
- **Structured Logging:** Generates clean, readable log strings with type and value inspection.
- **Configurable Output:** Toggle console printing on/off without breaking the workflow.
- **Force Execution:** Runs on every queue cycle (`IS_CHANGED = NaN`) for real-time debugging.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `any_value` | * | Wildcard input: accepts any data type (tensors, dicts, strings, etc.). |
| `checkpoint_name` | STRING | Custom label for the log entry (Default: `default`). |
| `text_color` | COMBO | Console text color: `default`, `red`, `green`, `blue`, `yellow`, `cyan`, `magenta`, `white`. |
| `console` | BOOLEAN | Enable/disable console output (Default: `True`). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `passthrough` | * | Exact copy of the input value, unchanged. |
| `log_string` | STRING | Formatted log string containing checkpoint name, type, and value (clean, no ANSI codes). |

---

---

### 🔹 Json Field Value Extractor
Extracts a specific field value from a JSON string using dot notation, preserving the original data type. Includes a passthrough output for seamless pipeline chaining.

#### ✨ Key Features
- **Dot Notation Support:** Navigate nested JSON objects using `parent.child.key` syntax.
- **Type Preservation:** Returns values as their native Python types (string, number, list, dict, etc.) for direct use in downstream nodes.
- **Exact Passthrough:** Outputs the original JSON string unchanged to prevent data loss in complex workflows.
- **Graceful Fallback:** Returns `None` on missing keys or invalid JSON without breaking the workflow.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `json_string` | STRING | Valid JSON string to parse. |
| `key` | STRING | Target field path using dot notation (e.g., `info.city`). |

####  Outputs
| Output | Type | Description |
|--------|------|-------------|
| `value` | * | Extracted value in its original type, or `None` if not found. |
| `json_passthrough` | STRING | Exact copy of the input JSON string for chaining. |

---

### 🔹 Json Field Remover
Removes specified fields from a JSON string using dot-notation paths. Supports multiple paths separated by `|` and returns a cleanly formatted JSON string.

#### ✨ Key Features
- **Multi-Path Support:** Remove multiple fields in a single pass using `|` delimiter.
- **Dot Notation Navigation:** Safely traverse nested JSON objects to target specific keys.
- **Safe Deletion:** Gracefully handles missing paths without throwing errors or breaking the workflow.
- **Auto-Formatting:** Outputs a properly indented, human-readable JSON string.

#### 📥 Input Parameters
| Parameter | Type | Description                                                       |
|-----------|------|-------------------------------------------------------------------|
| `json_string` | STRING | Valid JSON string to process.                                     |
| `key` | STRING | Dot-notation paths to remove, separated by `|` (e.g., `path.to.field1 | path.to.field2`). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `json_string` | STRING | Modified JSON string with specified fields removed and formatted with indentation. |

---

### 🔹 Json Field Replace Extend
Adds or replaces a field in a JSON string using dot-notation paths. Supports array indexing, automatic type casting, and optional value extension for string concatenation workflows.

####  Key Features
- **Dot & Array Notation:** Navigate and modify nested objects or arrays using paths like `parent.child` or `arr.0.id`.
- **Smart Type Casting:** Automatically converts input strings to `int`, `float`, `bool`, `null`, or valid JSON objects before assignment.
- **Value Extension:** When enabled, prepends new values to existing strings (`new_value, old_value`) instead of overwriting.
- **Safe Fallback Parsing:** Gracefully handles Python `repr()`-style dictionary strings if standard JSON parsing fails.
- **Silent Bypass:** Skips processing and returns the original JSON if the value field is empty.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `json_string` | STRING | Valid JSON string or dictionary-like structure to modify. |
| `key` | STRING | Dot-notation target path (e.g., `settings.theme` or `users.0.name`). |
| `value` | STRING | Value to assign. Auto-casts to native types or JSON structures. |
| `extend_value` | BOOLEAN | If `True`, prepends value to existing string instead of replacing (Default: `False`). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `json_string` | STRING | Modified JSON string with updated/added fields, formatted with indentation. |

---

### 🔹 Json Prompt To Text Prompt Converter
Converts a JSON object into a plain text prompt by extracting only values, ignoring keys. Automatically formats strings and lists with proper punctuation, filters empty data, and supports single-line or newline output.

####  Key Features
- **Value-Only Extraction:** Strips JSON keys, preserving only semantic values for clean prompt generation.
- **Auto-Punctuation:** Appends periods to strings and comma-separates list items, ending with a period.
- **Null/Empty Filtering:** Silently skips `null`, empty strings, and empty lists to prevent prompt pollution.
- **Recursive Flattening:** Handles deeply nested dictionaries and arrays without losing data structure context.
- **Flexible Formatting:** Toggle between space-separated or newline-separated output for multi-line prompts.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `json_string` | STRING | Valid JSON object to parse. |
| `new_line` | BOOLEAN | Join extracted values with newlines instead of spaces (Default: `False`). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `prompt` | STRING | Extracted values formatted as a continuous text prompt. |

---

### 🔹 Json Serialize Object
Serializes single Python objects or lists of objects into JSON strings. Designed for batch processing in ComfyUI workflows, converting arbitrary data structures (dicts, lists, primitives) into a standardized string format.

#### ✨ Key Features
- **Wildcard Input:** Accepts any Python object type via `*` connector.
- **Batch Processing:** Automatically wraps single objects into a list; handles pre-existing lists natively.
- **ComfyUI List Output:** Uses `OUTPUT_IS_LIST` to return a batch of JSON strings compatible with downstream nodes.
- **Safe Fallback:** Replaces unserializable objects with an empty string instead of breaking the workflow.
- **Unicode Support:** Preserves non-ASCII characters in output strings.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `input_data` | * | Single object or list of objects to serialize. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `output` | * | List of JSON strings, one per input item. |

---

### 🔹 Json Deserialize Object
Deserializes single JSON strings or lists of strings back into native Python objects. Designed for batch processing in ComfyUI workflows, converting standardized JSON strings back into dictionaries, lists, or primitives.

#### ✨ Key Features
- **Wildcard Input:** Accepts any input type, automatically routing strings or lists of strings.
- **Batch Processing:** Wraps single strings into a list; processes pre-existing lists natively.
- **ComfyUI List Output:** Uses `OUTPUT_IS_LIST` to return a batch of Python objects for downstream nodes.
- **Safe Fallback:** Replaces invalid or non-string inputs with `None` instead of breaking the workflow.
- **Error Isolation:** Handles malformed JSON per-item, preserving valid objects in the batch.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `input_data` | * | Single JSON string or list of JSON strings to deserialize. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `output` | * | List of deserialized Python objects (dicts, lists, primitives, or `None` on error). |

---

### 🔹 Json Format
Takes a JSON string (formatted or minified) and outputs a pretty-printed version. Useful for human-readable logging, debugging, or file saving.

#### ✨ Key Features
- **Auto-Formatting:** Converts minified or irregular JSON into a clean, indented structure.
- **Configurable Output:** Toggle ASCII escaping and key sorting for consistent serialization.
- **Graceful Error Handling:** Returns the original string or a clear error message based on workflow needs.
- **Silent Bypass:** Safely handles empty inputs without throwing exceptions.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `json_string` | STRING | Valid JSON string to format. |
| `ensure_ascii` | BOOLEAN | Escape non-ASCII characters to `\uXXXX` sequences (Default: `False`). |
| `sort_keys` | BOOLEAN | Sort dictionary keys alphabetically (Default: `False`). |
| `on_error_return_original` | BOOLEAN | Return original string on parse failure instead of an error message (Default: `True`). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `pretty_json` | STRING | Formatted JSON string with 4-space indentation. |

---

### 🔹 Json Minify
Takes a pretty-printed JSON string and outputs a minified (compact) version. Removes all unnecessary whitespace, newlines, and indentation for efficient storage or transmission.

#### ✨ Key Features
- **Compact Serialization:** Strips all formatting to produce the smallest possible valid JSON string.
- **Configurable Output:** Toggle ASCII escaping and key sorting for consistent, deterministic minification.
- **Graceful Error Handling:** Returns the original string or a clear error message based on workflow needs.
- **Silent Bypass:** Safely handles empty inputs without throwing exceptions.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `json_string` | STRING | Valid JSON string to minify. |
| `ensure_ascii` | BOOLEAN | Escape non-ASCII characters to `\uXXXX` sequences (Default: `False`). |
| `sort_keys` | BOOLEAN | Sort dictionary keys alphabetically (Default: `False`). |
| `on_error_return_original` | BOOLEAN | Return original string on parse failure instead of an error message (Default: `True`). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `minified_json` | STRING | Compact JSON string with all whitespace removed. |

---

### 🔹 Json Path Loader
Loads all JSON files from a specified folder. Forces re-execution to ensure fresh scans, supports sorting, limiting, and automatic output type inference.

#### ✨ Key Features
- **Fresh Scans:** `IS_CHANGED` uses a random seed to force re-execution, ensuring newly added files are always detected.
- **Flexible Sorting:** Sort files by name, creation date, modification date, or size (ascending/descending).
- **Batch Limit:** Control the number of files loaded to prevent memory overload.
- **Type Inference:** Automatically detects if loaded content is `INT`, `FLOAT`, `STRING`, or mixed, adjusting the output type accordingly.
- **Formatted Output:** Parses and re-dumps JSON with 4-space indentation for readability.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `folder_path` | STRING | Absolute or relative path to the folder containing JSON files. |
| `sort_by` | COMBO | Sorting criteria: `name`, `created`, `modified`, `size` (with `_desc` variants). |
| `limit` | INT | Maximum number of files to load. `0` loads all files (Default: `0`). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `output` | * | List of formatted JSON strings. Type adapts based on content (INT/FLOAT/STRING/*). |

---

### 🔹 Json Builder
Builds a JSON object from dynamic key-value pairs. Supports nested keys via dot notation, automatically skips empty fields, and outputs a cleanly formatted JSON string.

#### ✨ Key Features
- **Dynamic Pair Input:** Configurable number of key/value slots (1–100) via a single slider.
- **Nested Key Support:** Use dot notation (e.g., `user.profile.name`) to create nested JSON structures.
- **Empty Field Filtering:** Automatically ignores empty keys or values to keep output clean.
- **Formatted Output:** Returns a pretty-printed JSON string ready for downstream nodes or file saving.

#### 📥 Input Parameters
| Parameter                | Type | Description                                           |
|--------------------------|------|-------------------------------------------------------|
| `num_pairs`              | INT | Number of key-value pairs to process (range: 1–100).  |
| `key_1` to `key_100`     | STRING | Field names. Supports dot notation for nesting.       |
| `value_1` to `value_100` | STRING | Field values. Empty values are automatically skipped. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `json_output` | STRING | Formatted JSON string containing all valid key-value pairs. |

---

### 🔹 Json Pair Input
Creates a key-value pair with automatic type detection. Accepts any input type via wildcard, attempts to parse strings as JSON/numbers/booleans, and falls back to plain text if conversion fails.

#### ✨ Key Features
- **Wildcard Input:** Accepts any ComfyUI data type or raw string.
- **Smart Type Conversion:** Automatically converts strings to `int`, `float`, `bool`, `None`, or complex JSON structures.
- **Safe Fallback:** Returns the original string if type detection fails, preventing workflow breaks.
- **Disconnected Input Handling:** Treats unconnected or empty value slots as `None`.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `key` | STRING | Field name for the JSON pair. |
| `value` | * | Field value. Supports auto-conversion from string or direct passthrough. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `key` | STRING | Normalized string key. |
| `value` | * | Converted value in its detected native type, or `None` if empty/unconnected. |

---

---

### 🔹 String Builder
Concatenates multiple string inputs with a configurable separator. Supports optional newline injection for multi-line prompt construction.

#### ✨ Key Features
- **Dynamic Input Count:** Adjustable number of string slots (0–100) via `num_inputs` slider.
- **Flexible Separator:** Custom delimiter between segments (space, comma, custom text).
- **Newline Mode:** Injects line breaks while preserving separator formatting for structured prompts.
- **Type Safety:** Automatically converts all inputs to strings before concatenation.

#### 📥 Input Parameters
| Parameter | Type | Description                                                       |
|-----------|------|-------------------------------------------------------------------|
| `num_inputs` | INT | Number of string slots to process (range: 2–100).                 |
| `separator` | STRING | Delimiter inserted between each string segment (Default: `" "`).  |
| `newline` | BOOLEAN | Enable newline injection after each separator (Default: `False`). |
| `string_1` to `string_N` | STRING | Dynamic string inputs added based on `num_inputs`.                |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `STRING` | STRING | Final concatenated result with applied separator and newline logic. |

---

### 🔹 String Wrapper
Wraps input text with configurable prefix and suffix strings. Automatically trims whitespace and intelligently skips empty segments to produce clean, concatenated output.

#### ✨ Key Features
- **Smart Concatenation:** Joins non-empty parts with single spaces, avoiding double-spacing.
- **Whitespace Normalization:** Automatically strips leading/trailing whitespace from all inputs.
- **Empty Segment Handling:** Silently ignores empty prefix/suffix to prevent awkward spacing.
- **Simple Interface:** Three straightforward inputs for predictable text composition.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `prefix` | STRING | Optional text to prepend (trimmed, skipped if empty). |
| `input_text` | STRING | Main text content to wrap (trimmed). |
| `suffix` | STRING | Optional text to append (trimmed, skipped if empty). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `STRING` | STRING | Combined result: `prefix + input_text + suffix` with intelligent spacing. |

---

### 🔹 String Normalize
Cleans text input by removing line breaks and collapsing multiple whitespace characters into a single space. Ideal for sanitizing prompts, JSON values, or any user-generated text.

#### ✨ Key Features
- **Universal Input:** Accepts any data type via wildcard connector, auto-converting to string.
- **Whitespace Collapsing:** Replaces all whitespace sequences (`\n`, `\r`, `\t`, multiple spaces) with a single space.
- **Trimming:** Automatically removes leading and trailing whitespace from the result.
- **Safe Fallback:** Handles `None` or empty inputs gracefully without errors.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `string` | * | Input text or any value to normalize (auto-converted to string). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `normalized_string` | STRING | Cleaned text with single-space separators and no leading/trailing whitespace. |

---

---

### 🔹 Image Grid Cropper
Splits images or image batches into a grid of fixed-size crops. Automatically pads edge crops to maintain uniform dimensions, and optionally saves results directly to disk.

#### ✨ Key Features
- **Batch & Single Support:** Handles both `[B, H, W, C]` and `[H, W, C]` tensor formats seamlessly.
- **Automatic Padding:** Edge crops smaller than the target size are zero-padded to ensure uniform output.
- **Optional Disk Export:** Saves each crop as a PNG file with customizable naming patterns.
- **Channel Agnostic:** Supports grayscale (1), RGB (3), and RGBA (4) images.
- **Deterministic Output:** Returns a stacked batch of crops ready for downstream processing.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `image` | IMAGE | Input image tensor or batch of tensors. |
| `rows` | INT | Number of grid rows (Default: `2`). |
| `cols` | INT | Number of grid columns (Default: `2`). |
| `block_width` | INT | Target crop width in pixels (Default: `256`). |
| `block_height` | INT | Target crop height in pixels (Default: `256`). |
| `save_path` | STRING | Directory path for saving cropped images. |
| `filename` | STRING | Base filename for saved crops (e.g., `crop`). |
| `save_to_folder` | BOOLEAN | Enable/disable disk saving (Default: `False`). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `images` | IMAGE | Batch tensor containing all cropped regions `[rows*cols, H, W, C]`. |

---

### 🔹 Image Cropper
Crops images from a batch using explicit margin offsets (left, right, top, bottom). Supports optional size restoration via bilinear interpolation and direct disk export.

#### ✨ Key Features
- **Margin-Based Cropping:** Precise control over crop boundaries from all four sides.
- **Size Restoration:** Optionally resizes cropped regions back to original dimensions using bilinear interpolation.
- **Batch Processing:** Handles `[B, H, W, C]` tensors natively.
- **Disk Export:** Saves each cropped frame as a PNG with sequential indexing.
- **Channel Agnostic:** Supports grayscale (1), RGB (3), and RGBA (4) images.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `images` | IMAGE | Input batch tensor `[B, H, W, C]`. |
| `left` | INT | Pixels to crop from the left edge (Default: `0`). |
| `right` | INT | Pixels to crop from the right edge (Default: `0`). |
| `top` | INT | Pixels to crop from the top edge (Default: `0`). |
| `bottom` | INT | Pixels to crop from the bottom edge (Default: `0`). |
| `restore_size` | BOOLEAN | Resize cropped output back to original `H x W` (Default: `False`). |
| `save_path` | STRING | Directory path for saving cropped images. |
| `filename` | STRING | Base filename for saved crops (e.g., `crop`). |
| `save_to_folder` | BOOLEAN | Enable/disable disk saving (Default: `False`). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `cropped_images` | IMAGE | Cropped (and optionally resized) batch tensor. |

---

### 🔹 Image Ratio Resizer
Resizes images to a specific aspect ratio while maintaining original proportions. Uses a "cover" strategy with center cropping to achieve the target ratio without distortion or padding.

#### ✨ Key Features
- **Smart Orientation Detection:** Automatically swaps landscape ratios to portrait equivalents when processing vertical images.
- **Cover-Mode Resizing:** Scales image to fully cover target dimensions, then center-crops for clean composition.
- **Batch Support:** Handles both single `[H, W, C]` and batch `[B, H, W, C]` tensors.
- **Preset & Custom Ratios:** Choose from common aspect ratios or define custom `x:y` values.
- **Dimension Output:** Returns final width/height integers for downstream node coordination.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `image` | IMAGE | Input image tensor or batch. |
| `aspect_ratio` | COMBO | Target ratio preset or `custom` (Default: `16:9 (Landscape)`). |
| `custom_x` | INT | Custom ratio width component (used only if `aspect_ratio == "custom"`). |
| `custom_y` | INT | Custom ratio height component (used only if `aspect_ratio == "custom"`). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `resized_image` | IMAGE | Image cropped/resized to exact target aspect ratio. |
| `width` | INT | Final output width in pixels. |
| `height` | INT | Final output height in pixels. |

---

### 🔹 Image Get Size
Extracts width, height, and resolution from an input image tensor. Supports optional image input for dynamic workflow planning and passes the original image through for seamless chaining.

#### ✨ Key Features
- **Optional Input:** Works without an connected image, returning zero dimensions for logic-only workflows.
- **Batch-Aware:** Correctly reads dimensions from ComfyUI's `[B, H, W, C]` tensor format.
- **Flexible Resolution:** Toggle between minimum or maximum side length for adaptive workflows.
- **Passthrough Support:** Returns the original image unchanged to maintain pipeline continuity.
- **Zero Overhead:** Pure metadata extraction with no image copying or processing when an image is present.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `image` | IMAGE | Optional input image tensor (single or batch). If omitted, returns 0 for all dimensions. |
| `use_min_side` | BOOLEAN | If `True`, returns `min(width, height)` as resolution; else `max()` (Default: `True`). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `image_passthrough` | IMAGE | The original input image, or `None` if no image was provided. |
| `width` | INT | Image width in pixels (0 if no image). |
| `height` | INT | Image height in pixels (0 if no image). |
| `resolution` | INT | Selected side length (`min` or `max`) for conditional logic (0 if no image). |

---

### 🔹 Image Desired Resolution
Crops and resizes images to match target aspect ratios for BiRefNet/WAN pipelines. Supports optional image input for dimension-only calculation mode.

#### ✨ Key Features
- **Optional Image Input:** Returns computed dimensions even without an image connected, enabling dynamic resolution planning.
- **Aspect Ratio Presets:** Supports common ratios (21:9, 16:9, 4:3, 3:2, 1:1) with automatic orientation handling.
- **Center Crop Strategy:** Crops to target ratio before resizing to preserve composition and avoid distortion.
- **16-Pixel Alignment:** All output dimensions are rounded up to multiples of 16 for model compatibility.
- **Batch Processing:** Handles `[B, H, W, C]` tensors natively.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `image` | IMAGE | Optional input image tensor. If omitted, only dimensions are computed. |
| `min_side` | INT | Minimum side length in pixels (range: 360–1440, step: 16). |
| `aspect_ratio` | COMBO | Target aspect ratio preset (Default: `16:9`). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `image` | IMAGE | Resized image tensor, or `None` if no input was provided. |
| `width` | INT | Final output width (aligned to 16px). |
| `height` | INT | Final output height (aligned to 16px). |

---

### 🔹 Images Load With Metadata
Batch loads all supported images from a directory, extracting embedded metadata and alpha masks. Returns true lists for seamless pipeline iteration.

#### ✨ Key Features
- **Universal Format Support:** PNG, JPG, JPEG, WEBP, BMP, TIFF.
- **Metadata Extraction:** Reads PNG text chunks, EXIF data, and `comfy_metadata` JSON blobs.
- **Smart Type Conversion:** Automatically restores native Python types from string values.
- **Alpha Handling:** Extracts transparency as inverted ComfyUI-compatible masks.
- **Flexible Sorting:** By name, modification date, or filesystem order.
- **Batch Limiting:** Control the number of loaded images to manage memory usage.
- **Key Filtering:** Extract specific metadata fields across the entire batch.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `directory_path` | STRING | Path to image directory. |
| `sort_by` | COMBO | `name`, `date`, or `none`. |
| `max_images` | INT | Maximum number of images to load (`-1` for all). |
| `extract_key` | STRING | Optional dot-notation key to extract separately. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `image` | IMAGE | List of image tensors `[B, H, W, C]`. |
| `mask` | MASK | List of alpha masks or empty tensors. |
| `metadata_json` | STRING | Full metadata JSON per image. |
| `metadata_value` | STRING | Extracted value for `extract_key` (or empty). |

---

### 🔹 Image Load With Metadata
Loads a single uploaded image with direct metadata extraction. Ensures data accuracy by reading directly from the file on every execution.

#### ✨ Key Features
- **Direct File Reading:** Always reads fresh metadata from the source file, ensuring 100% accuracy.
- **Mask Editor Safe:** Reliable operation even when ComfyUI generates temporary clipspace files.
- **Nested Key Support:** Extract deep values using dot notation (e.g., `settings.model.seed`).
- **Standard Output:** Compatible with all native ComfyUI image/mask pipelines.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `image` | COMBO | Dropdown of uploaded images in `input/` directory. |
| `extract_key` | STRING | Optional dot-notation key to extract. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `image` | IMAGE | Loaded image tensor `[1, H, W, C]`. |
| `mask` | MASK | Alpha channel mask or empty tensor. |
| `metadata_json` | STRING | Complete metadata JSON. |
| `metadata_value` | STRING | Extracted nested value or empty string. |

---

### 🔹 Image Save With Metadata
Saves images as PNG with embedded custom metadata, workflow data, and optional captions. No preview overhead; optimized for reliable batch archiving.

#### ✨ Key Features
- **Metadata Embedding:** Stores JSON in PNG `tEXt`/`zTXt`/`iTXt` chunks automatically.
- **Workflow Preservation:** Optionally saves full ComfyUI generation graph.
- **Sequential Numbering:** Auto-increments filenames based on existing PNGs only.
- **Controlled Caption Export:** Toggle switch to enable/disable `.txt` file creation independently of input data.
- **Compression Control:** Adjustable PNG compression level (0–9).
- **Universal Paths:** Supports absolute/relative directories; auto-creates missing folders.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `images` | IMAGE | Input image batch. |
| `save_directory` | STRING | Target output path. |
| `filename_prefix` | STRING | Prefix for sequential naming. |
| `save_workflow` | BOOLEAN | Embed ComfyUI workflow JSON (Default: `True`). |
| `save_captions` | BOOLEAN | Enable saving of `.txt` caption files (Default: `False`). |
| `metadata_json` | STRING | Custom metadata to embed. |
| `compression_level` | INT | PNG compression 0–9 (Default: `4`). |
| `captions` | STRING | Optional text for `.txt` export. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `images` | IMAGE | Passthrough of input images. |
| `saved_paths` | STRING | Comma-separated list of saved file paths. |

---

### 🔹 Image Resolution Calculator
Calculates optimal image dimensions based on target megapixels and aspect ratio. Ensures all outputs are aligned to specific pixel boundaries (8, 16, 32, or 64) for model compatibility. Supports both preset ratios and custom string inputs.

#### ✨ Key Features
- **Megapixel Targeting:** Precisely calculates width and height to match a desired total pixel count.
- **Alignment Control:** Rounds dimensions to the nearest multiple of 8, 16, 32, or 64 to satisfy encoder requirements.
- **Flexible Ratios:** Choose from 20+ common presets (from 1:1 to 32:9) or enable custom ratio input.
- **Chaining Support:** Outputs the raw aspect ratio string (e.g., `16:9`) for seamless connection to other nodes like resizers or video encoders.
- **Zero Overhead:** Pure mathematical calculation with no image processing or preview generation.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `megapixel` | COMBO | Target resolution in megapixels (0.1 MP to 12.0 MP). |
| `aspect_ratio` | COMBO | Preset aspect ratio selector (e.g., `16:9`, `3:2`). |
| `divisible_by` | COMBO | Pixel alignment boundary (`8`, `16`, `32`, or `64`). |
| `custom_ratio` | BOOLEAN | Enable manual entry of aspect ratio via text field. |
| `custom_aspect_ratio` | STRING | Manual ratio input (format `W:H`, e.g., `2.35:1`). Used only if `custom_ratio` is enabled. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `width` | INT | Calculated image width in pixels. |
| `height` | INT | Calculated image height in pixels. |
| `resolution` | STRING | Formatted resolution string (e.g., `1024 x 768`). |
| `aspect_ratio` | STRING | Raw aspect ratio string (e.g., `4:3`) for downstream node chaining. |

---

---

### 🔹 Format Date Path
Generates a dynamic file path by replacing custom date/time tokens with the current system time. Forces re-execution on every run to ensure timestamps are always up-to-date.

#### ✨ Key Features
- **Real-Time Generation:** Uses `IS_CHANGED = NaN` to guarantee fresh paths on every workflow execution.
- **Custom Token Syntax:** Supports `%date:yyyy-MM-dd%`, `%date:hhmmss%`, and standard Python `strftime` formats.
- **Automatic Mapping:** Converts common UI tokens (`yyyy`, `MM`, `dd`, `HH`, `hh`, `mm`, `ss`) to Python `strftime` codes.
- **Error Fallback:** Returns a clear error string if template parsing fails, preventing workflow crashes.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `template` | STRING | Path string containing `%date:...%` placeholders. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `formatted_path` | STRING | Fully resolved path with current date/time inserted. |

---

### 🔹 File Save Path
Constructs a structured absolute path for saving files based on project root, name, and content type. Supports optional date partitioning to keep outputs organized chronologically or in flat structures.

#### ✨ Key Features
- **Flexible Hierarchy:** Assembles `{root}/{project}/{type}/` with an optional `{YYYY-MM-DD}` subfolder.
- **System Expansion:** Resolves `~` and relative paths to absolute system paths via `expanduser().resolve()`.
- **Toggleable Date Partitioning:** Enable or disable automatic date folder creation based on workflow needs.
- **Project Tracking:** Returns both the full path and the project name for downstream routing.
- **Safe Fallback:** Returns a clear error string on path construction failure without breaking the workflow.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `project_root` | STRING | Base directory for all projects (supports `~` expansion). |
| `project_name` | STRING | Subfolder name for the current project. |
| `sub_folder_name` | STRING | Content type folder (e.g., `image`, `video`, `audio`). |
| `use_date_folder` | BOOLEAN | Append current date (`YYYY-MM-DD`) to the path (Default: `True`). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `save_path` | STRING | Complete absolute path (with or without date folder). |
| `project_name` | STRING | Passthrough of the input project name. |

---

---

 ### 🔹 Text Save To File
Saves text content to disk using a structured project-based path system. Supports both unique sequential file creation and single-file append mode with custom separators for logging and dataset building.

#### ✨ Key Features
- **Structured Path Building:** Uses `{root}/{project}/{type}/` hierarchy consistent with `FileSavePath` node.
- **Optional Date Partitioning:** Toggleable date folder (`YYYY-MM-DD`) for chronological organization.
- **Dual Write Modes:** Create uniquely numbered files (`_00001`) OR append all entries to a single file.
- **Custom Separators:** Configurable delimiter (e.g., `\n--\n`) between entries in append mode.
- **Auto-Collision Avoidance:** In unique mode, never overwrites existing files; automatically finds next available index.
- **Date Placeholders:** Supports `%date:FORMAT%` tokens in filenames for dynamic naming.
- **Empty Input Guard:** Silently skips saving if input text is empty or whitespace-only.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `project_root` | STRING | Base directory for all outputs (supports `~` expansion). |
| `project_name` | STRING | Project subfolder name. |
| `sub_folder_name` | STRING | Content type folder (e.g., `text`, `prompts`). |
| `file_name` | STRING | Base filename. Supports `%date:FORMAT%` placeholders. |
| `use_date_folder` | BOOLEAN | Append current date folder to path (Default: `True`). |
| `extension` | COMBO | File extension (`.txt`, `.json`, `.info`, `.meta`, `.log`). |
| `append_mode` | BOOLEAN | If `True`, write all data to one file; if `False`, create numbered files (Default: `False`). |
| `separator` | STRING | Delimiter inserted between entries in append mode (Default: `\n--\n`). |
| `text` | STRING | Optional text content to save. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| *(None)* | - | `OUTPUT_NODE` only. File is written directly to disk. |

---

### 🔹 Text Load From File
Reads text content from a specified file path. Supports splitting content into a list of strings based on a custom separator for batch processing workflows.

#### ✨ Key Features
- **Flexible Reading:** Choose between reading the whole file as one string or splitting it into multiple parts.
- **Batch Ready:** Always returns a list of strings compatible with ComfyUI's batch nodes.
- **Supported Formats:** Works with `.txt`, `.json`, `.info`, `.meta`, and `.log` files.
- **Custom Delimiters:** Use any string (including newlines) to split text into individual prompts or entries.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `file_path` | STRING | Absolute or relative path to the text file. |
| `mode` | COMBO | `single`: read entire file. `split`: divide by separator. |
| `separator` | STRING | Delimiter used for splitting in `split` mode (Default: `\n--\n`). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `text` | STRING | List of strings (one item in `single` mode, multiple in `split` mode). |

---

### 🔹 Text Load From Directory
Scans a directory for text files and loads their content. Offers two modes: reading each file as a separate entry or splitting all file contents into a single flat list of items.

#### ✨ Key Features
- **Directory Scanning:** Automatically finds all files with the selected extension in a target folder.
- **Markdown Support:** `.md` files are loaded like any other text file.
- **Sorting Options:** Process files by name or modification date to maintain order.
- **Flat List Mode:** In `split` mode, combines contents of all files into one continuous list of prompts/entries.
- **Per-File Mode:** In `single` mode, returns a list where each item represents one full file.
- **Source File Names:** The second output returns the name of the file each item came from, aligned element by element with the content list.
- **Error Resilience:** Skips unreadable files without breaking the workflow.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `directory_path` | STRING | Path to the folder containing text files. |
| `extension` | COMBO | File extension to search for (`.txt`, `.json`, `.info`, `.meta`, `.log`, `.md`). |
| `mode` | COMBO | `single`: one string per file. `split`: split all content by separator. |
| `sort_by` | COMBO | Sort files by `name` or `date`. |
| `separator` | STRING | Delimiter used for splitting in `split` mode (Default: `\n--\n`). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `text` | STRING | List of loaded strings. Count depends on mode and file contents. |
| `file_name` | STRING | Parallel list of source file names (repeated per item in `split` mode). |

#### 🔸 Variant: Text LoadFromDirectory (List)
The same loading rules, but every input is treated as a single value and the node has no `OUTPUT_IS_LIST`, so an extra input selects what is returned.

| Extra input | Type | Description |
|-------------|------|-------------|
| `index` | INT | `0`-based entry to return. Keep `-1` to return both outputs as full lists (default, historical behaviour). |

- `index = -1`: both outputs are lists with one element per loaded entry.
- `index >= 0`: both outputs are plain strings — content and file name of the selected entry.
- The index counts loaded entries, so in `split` mode it addresses a separator-delimited part rather than a whole file.
- An index outside the loaded range raises an error instead of returning empty output.

---

### 🔹 Generation Loop Start
Opens a sequential generation loop. The part of the workflow between this node and `Generation Loop End` runs the selected number of times, one iteration after another — it is not processed as a batch. The iteration count lives on this node.

#### ✨ Key Features
- **Sequential iterations:** the loop body is expanded into one copy per iteration, and every copy waits for the result of the previous one, so each iteration is a separate generation pass.
- **Body membership:** only the nodes reachable from this node belong to the body and are duplicated per iteration. Nodes that do not depend on the loop (checkpoint loaders, empty latents, blank images) run once and are reused by every iteration.
- **Prompt by index:** the `index` output drives prompt selection — connect it to the `index` input of `Text LoadFromDirectory (List)` to take prompts from a folder one by one.
- **Index offset:** `start_index` lets a run continue from any entry instead of starting at the first file.
- **Loop bounds:** `is_first` / `is_last` mark the boundary iterations, for example to run post-processing only once.
- **Nesting:** `parent_iteration` places this loop inside an outer one.
- **Host loop engine:** expansion is delegated to the built-in ComfyUI loop mechanism, so the semantics match the standard **Start Loop** / **End Loop** pair (ComfyUI 0.50.0 or newer).

#### ⏱ Timing rules
| Node placement | When it runs |
|----------------|--------------|
| Reachable from `Generation Loop Start` | Once per iteration, inside that iteration. |
| Reachable from `Generation Loop Start` **and** wired to `termination*` of the End node | Once per iteration, and the next iteration waits for it. |
| Not reachable from `Generation Loop Start` | Once, outside the loop; the value is shared by all iterations. |
| After `Generation Loop End` | Once, after the last iteration finished — batch-like timing. |

**Preview Image** and **Save Image** must sit inside the loop to show and write each generation while the loop is still running.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `num_iterations` | INT | Number of times the loop body runs. Default `4`, minimum `0`. |
| `start_index` | INT | First value of the `index` output. Default `0`. |
| `parent_iteration` | INT | Optional. Connect the `index` output of an outer `Generation Loop Start` to nest this loop inside it. |
| `initial_iteration_value` | Any | Optional. Value exposed to the first iteration through the loop carried value. |
| `cache_iterations` | BOOLEAN | Optional (advanced). Reuse unchanged iteration results instead of regenerating every iteration. Default `false`. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `index` | INT | Iteration counter starting at `start_index`. Connect it to the `index` input of `Text LoadFromDirectory (List)`. |
| `is_first` | BOOLEAN | `true` during the first iteration. |
| `is_last` | BOOLEAN | `true` during the last iteration. |

---

### 🔹 Generation Loop End
Closes a `Generation Loop Start`. Every branch of the loop body has to reach this node — that is what makes the iterations sequential, and a body that reaches an output node without passing this node is rejected by ComfyUI with a "Loop body is not closed" error.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `output_value` | Any | Body result to return, usually the decoded `IMAGE` (or `LATENT`) of the iteration. |
| `next_iteration_value` | Any | Optional. Value passed to the next iteration through the loop carried value. |
| `accumulate` | BOOLEAN | `true`: return the value of every iteration. `false`: return only the last one. Default `false`. |
| `terminations` | Any (multi) | Optional. Outputs of body nodes that must run on every iteration — preview, save, log; their values are not returned, and the next iteration waits for them. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `outputs` | same as `output_value` | The last iteration value, or one value per iteration when `accumulate` is enabled. Released only after the loop has finished. |

#### 🔁 Recipe: one generation per prompt file
1. Put `Text LoadFromDirectory (List)` inside the loop and connect `index` of `Generation Loop Start` to its `index` input; set `num_iterations` to the number of prompt files.
2. Feed `text` into `CLIP Text Encode`, then through the sampler and `VAE Decode` — all inside the loop. Keep model loaders and empty latents outside the loop: they do not depend on the iteration, so they run once and every iteration reuses them.
3. Put **Preview Image** and **Save Image** inside the loop, right after `VAE Decode`, and connect their image outputs to `termination0` and `termination1` of `Generation Loop End`. Each generation is then shown and written to disk before the next iteration starts.
4. Optional: connect `file_name` of `Text LoadFromDirectory (List)` to `filename_prefix` of **Save Image** to get one file per prompt file instead of a single counter sequence.
5. Optional: let the loop length follow the folder — take a second `Text LoadFromDirectory (List)` with `index = -1`, run its `text` output through `Any ListLength` and connect `count` to `num_iterations`.
6. Use `output_value` and `accumulate` only for work that has to happen after the loop: a node placed after `Generation Loop End` receives all iteration values at once, so a **Save Image** placed there writes everything only after the whole loop is finished.

---

### 🔹 Text Find And Replace
Advanced text substitution tool that supports both simple string replacement and powerful Regular Expressions. Allows for batch processing of multiple find/replace pairs using a pipe (`|`) separator.

#### ✨ Key Features
- **Batch Replacement:** Process multiple find/replace pairs in a single pass by separating terms with `|`.
- **Regex Support:** Enable Regular Expressions for complex pattern matching (e.g., removing specific formats, finding word boundaries).
- **Case Control:** Toggle case-sensitive matching to ensure precise replacements or broad updates.
- **Smart Mapping:** Automatically maps find terms to replace terms; if fewer replacements are provided, extra matches are removed (replaced with empty string).
- **Error Resilience:** Gracefully handles invalid Regex patterns by skipping them and logging the error without breaking the workflow.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `text` | STRING | The source text to process. |
| `find_text` | STRING | Text or phrase to find. |
| `replace_text` | STRING | Text to replace with. |
| `use_regex` | BOOLEAN | Treat `find_text` as Regular Expressions (Default: `False`). |
| `case_sensitive` | BOOLEAN | Enable case-sensitive matching (Default: `False`). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `result_text` | STRING | The modified text after all replacements have been applied. |

### 🔹 Text Keyword Checker
Scans input text for the presence of specific keywords or phrases. Returns a boolean flag indicating if any match was found, while passing the original text through unchanged for seamless workflow integration.

#### ✨ Key Features
- **Multi-Keyword Support:** Check for multiple terms simultaneously by separating them with a pipe (`|`) character.
- **Case Control:** Toggle case-sensitive matching to find exact capitalization or ignore it for broader detection.
- **Non-Destructive:** Outputs the original text unmodified, allowing it to be used in downstream nodes regardless of the check result.
- **Conditional Routing:** Ideal for use with `Switch Any` or conditional logic to filter out unwanted content (e.g., NSFW tags, errors) or trigger specific actions.
- **Detailed Logging:** Logs which keyword was matched (if any) for debugging and tracking.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `text` | STRING | The source text to scan. |
| `keywords` | STRING | List of keywords or phrases to search for |
| `case_sensitive` | BOOLEAN | Enable case-sensitive matching (Default: `False`). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `text_passthrough` | STRING | The original input text, unchanged. |
| `is_found` | BOOLEAN | `True` if any keyword was found, `False` otherwise. |

### 🔹 Text Wrapper Batch
Applies a common prefix and suffix to every string in a batch. Ideal for adding system instructions, negative prompts, or consistent formatting to lists of generated texts without manual concatenation.

#### ✨ Key Features
- **Batch Processing:** Automatically handles lists of strings (`OUTPUT_IS_LIST`), applying changes to each element individually.
- **Flexible Wrapping:** Add text before (prefix) and/or after (suffix) each entry.
- **Custom Separators:** Define the delimiter between the wrapper and the main text (default is a space).
- **Smart Cleaning:** Automatically trims whitespace from inputs and skips empty segments to prevent double-spacing.
- **Universal Input:** Accepts both single strings and lists, making it compatible with most text-generation nodes.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `prefix` | STRING | Text to add before each string (e.g., "Masterpiece, best quality,"). |
| `strings` | STRING | List of strings to wrap. Accepts output from nodes returning `LIST[STRING]`. |
| `suffix` | STRING | Text to add after each string (e.g., ", high resolution"). |
| `separator` | STRING | Delimiter inserted between prefix, text, and suffix (Default: `" "`). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `wrapped_strings` | STRING | List of strings with applied prefix and suffix. |

---

---
###  Any List Length
Returns the total count of items in any list object passed via Wildcard. Essential for determining batch size before processing or configuring loop iterations. Works with strings, images, latents, or mixed types without type conversion.

#### ✨ Key Features
- **Type Agnostic:** Accepts lists of any data type (STRING, IMAGE, LATENT, INT) via Wildcard input.
- **Safe Fallback:** Automatically wraps non-list inputs into a single-item list to prevent errors.
- **Zero Overhead:** Pure metadata extraction with no data copying or modification.
- **Universal Compatibility:** Designed to work seamlessly with outputs from `AnyListIndexer`, `TextLoadFromFileList`, and other list-returning nodes.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `input_list` | * | List object to measure. Accepts any data type via Wildcard. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `count` | INT | Total number of items in the input list. |

---

###  Any Get Item
Retrieves a specific element from a list by index without type conversion. Returns the item in its native format, making it safe for use with images, latents, and complex objects. Returns `None` if the index is out of bounds.

#### ✨ Key Features
- **Zero-Copy Access:** Returns the original object reference without cloning or converting to string.
- **Bounds Safety:** Logs an error and returns `None` instead of crashing when index exceeds list length.
- **Wildcard Output:** Preserves the exact type of the retrieved item for downstream compatibility.
- **Flexible Indexing:** Supports dynamic integer inputs for programmatic list navigation.

####  Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `input_list` | * | Source list object. Accepts any data type via Wildcard. |
| `index` | INT | Zero-based position of the item to retrieve (Default: `0`). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `item` | * | The element at the specified index in its original type, or `None` if out of bounds. |

---

### 🔹 Any List Indexer
Splits a list into two parallel outputs: the original items (preserving their native types) and their corresponding integer indices `[0, 1, 2...]`. Enables synchronized processing of data and positional metadata.

#### ✨ Key Features
- **Parallel Streams:** Outputs both items and indices as separate Wildcard lists for independent routing.
- **Type Preservation:** Items are returned exactly as received — no string conversion or serialization.
- **Sequential Indices:** Generates a clean integer sequence matching the input list length.
- **Batch Bridge:** Ideal for connecting list-based logic to batch-processing nodes that require positional context.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `input_list` | * | Source list to split. Accepts any data type via Wildcard. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `items` | * | Original list elements in their native types. |
| `indices` | * | Integer list `[0, 1, 2, ...]` matching the item positions. |

---

### 🔹 Any List To Batch
Converts a list object received via Wildcard into a ComfyUI batch output (`OUTPUT_IS_LIST`). Triggers automatic unpacking so downstream nodes process each item individually. Essential for bridging structural list operations with standard batch workflows.

#### ✨ Key Features
- **Batch Activation:** Adds `OUTPUT_IS_LIST` flag to force ComfyUI to iterate over each list element.
- **Type Transparent:** Works with any data type — strings, tensors, dictionaries, or primitives.
- **Safe Wrapping:** Converts single non-list inputs into a one-element batch automatically.
- **Workflow Bridge:** Connects list-manipulation nodes (like `AnyListIndexer`) to generators, savers, and processors expecting batched inputs.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `input_list` | * | List object to convert to batch. Accepts any data type via Wildcard. |

####  Outputs
| Output | Type | Description |
|--------|------|-------------|
| `output_batch` | * | Batch-ready output that triggers per-item execution in downstream nodes. |

---

---

### 🔹 YAML Save Prompt
Saves positive and negative prompts into a hierarchically organized YAML database. Supports person → type → group → sub-group nesting with automatic whitespace normalization and toggle-controlled saving.

#### ✨ Key Features
- **Hierarchical Storage:** Organizes prompts by `person_name → prompt_type → group_name → [sub_group]`.
- **Toggle Protection:** Only writes to disk when `save_enabled` is `True`.
- **Auto-Cleaning:** Flattens multiline inputs into single-line strings with normalized spacing.
- **Safe Append Logic:** Loads existing database, appends new entry, and preserves YAML structure.
- **Corruption Fallback:** Automatically resets to an empty database if the target YAML file is malformed.
- **Passthrough Outputs:** Returns original prompts unchanged for downstream node chaining.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `positive_prompt` | STRING | Main prompt text to save. |
| `negative_prompt` | STRING | Negative prompt text to save. |
| `save_enabled` | BOOLEAN | Master switch to trigger disk write (Default: `False`). |
| `file_path` | STRING | Target YAML database path (supports relative/absolute). |
| `person_name` | STRING | Top-level author/project key. |
| `prompt_type` | COMBO | `text-to-image` or `image-to-video`. |
| `group_name` | STRING | Category name for grouping related prompts. |
| `sub_group_name` | STRING | Optional sub-category (leave empty to store at group root). |
| `prompt_name` | STRING | Descriptive label for the specific prompt entry. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `positive_prompt` | STRING | Passthrough of the original positive prompt. |
| `negative_prompt` | STRING | Passthrough of the original negative prompt. |

---

### 🔹 YAML Load Prompt
Loads prompts from a hierarchical YAML database as synchronized lists of positive and negative strings. Designed for seamless iteration with `OUTPUT_IS_LIST` and ComfyUI loop nodes.

#### ✨ Key Features
- **Synchronized List Output:** Returns matching positive/negative pairs via `OUTPUT_IS_LIST = (True, True)`.
- **Targeted Filtering:** Optionally filter by `prompt_name` for precise retrieval.
- **Limit Control:** Cap the number of returned prompts to prevent workflow overload.
- **Hierarchical Navigation:** Resolves `person → type → group → [sub_group]` paths automatically.
- **Force Refresh:** `IS_CHANGED = NaN` ensures database is re-read on every execution.
- **Graceful Fallback:** Returns empty lists if file/path is missing or malformed, never breaking the graph.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `file_path` | STRING | Path to the YAML prompts database. |
| `person_name` | STRING | Top-level author/project key. |
| `prompt_type` | COMBO | `text-to-image` or `image-to-video`. |
| `group_name` | STRING | Category/group name within the hierarchy. |
| `sub_group_name` | STRING | Optional sub-category (leave empty to load entire group). |
| `prompt_name` | STRING | Optional exact match filter for a specific prompt. |
| `limit` | INT | Maximum number of prompt pairs to return (`0` = unlimited). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `POSITIVE` | STRING | List of positive prompt strings. |
| `NEGATIVE` | STRING | List of negative prompt strings (synchronized with positive). |

---

---

### 🔹 Save Video With Metadata
Encodes image batches to MP4 with embedded metadata (title, artist, genre, etc.) and optional cover image. Uses FFmpeg with quality presets for lossless, high, or medium output.

#### ✨ Key Features
- **Quality Presets:** `lossless` (CRF 0), `high` (CRF 17), `medium` (CRF 23) with matching FFmpeg presets.
- **Metadata Embedding:** Supports standard MP4 tags via `-metadata` flags.
- **Cover Image:** Attaches thumbnail as `attached_pic` disposition.
- **Fast Start:** `-movflags +faststart` for web streaming compatibility.
- **Force Execution:** `IS_CHANGED = NaN` ensures re-encoding on every run.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `images` | IMAGE | Input batch `[B, H, W, C]`. |
| `output_path` | STRING | Target directory for MP4 file. |
| `filename` | STRING | Output filename (without extension). |
| `fps` | FLOAT | Frames per second (12–60). |
| `quality` | COMBO | `lossless`, `high`, or `medium`. |
| `cover_image` | IMAGE | Optional thumbnail for embedding. |
| `title`/`artist`/`album`/etc. | STRING | Standard MP4 metadata fields. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `video_path` | STRING | Absolute path to saved MP4 file. |

---

### 🔹 Generate Creation Time
Produces ISO-formatted timestamps for video metadata. Supports current time or custom input with validation.

#### ✨ Key Features
- **Real-Time or Custom:** Toggle between `now()` and user-defined datetime.
- **Format Validation:** Ensures `YYYY-MM-DD HH:MM:SS` structure for custom values.
- **Force Refresh:** `IS_CHANGED = NaN` guarantees fresh timestamp on every execution.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `use_current_time` | BOOLEAN | Use `datetime.now()` if `True` (Default: `True`). |
| `custom_datetime` | STRING | Manual timestamp in `YYYY-MM-DD HH:MM:SS` format. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `creation_time` | STRING | Formatted timestamp string. |

---

### 🔹 Text Watermark
Adds customizable text overlays with RTL language support, auto-scaling, and precise positioning controls.

#### ✨ Key Features
- **RTL Support:** Automatic BiDi handling for Arabic/Hebrew via `python-bidi` (fallback to manual reversal).
- **Auto-Scaling:** Font size adapts to image dimensions (`width`, `height`, or `diagonal` reference).
- **Flexible Layout:** Horizontal/vertical orientation, 3×3 positioning grid, margin offsets.
- **Visual Polish:** White text with black stroke, adjustable opacity, anti-aliased rendering.
- **Batch Processing:** Applies watermark to entire image sequence in one pass.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `images` | IMAGE | Input batch. |
| `text` | STRING | Watermark content. |
| `font_name` | COMBO | System font selector. |
| `base_font_size` | INT | Starting font size (8–500). |
| `auto_scale` | BOOLEAN | Enable dynamic sizing (Default: `True`). |
| `auto_scale_factor` | FLOAT | Scale ratio relative to reference dimension (0.005–0.1). |
| `scale_reference` | COMBO | `width`, `height`, or `diagonal`. |
| `text_orientation` | COMBO | `horizontal` or `vertical`. |
| `text_vertical_pos` / `text_horizontal_pos` | COMBO | 3-position selectors for alignment. |
| `vertical_text_direction` | COMBO | `top-to-bottom` or `bottom-to-top` for vertical mode. |
| `opacity` | FLOAT | Text transparency (0.0–1.0). |
| `margin_x` / `margin_y` | INT | Offset from edges (-500 to 500). |
| `force_rtl` | BOOLEAN | Override auto-detection for RTL languages. |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `watermarked_images` | IMAGE | Batch with applied watermark. |

---

### 🔹 Image Watermark
Overlays image watermarks with scaling modes, positioning presets, opacity control, and rotation.

#### ✨ Key Features
- **Scaling Modes:** `percentage` (relative to min dimension), `fixed`, `fit_width`, `fit_height`.
- **Positioning:** 3×3 grid with independent X/Y margin offsets.
- **Alpha Handling:** Supports transparency via alpha channel or external mask input.
- **Rotation & Opacity:** Apply angle (-180° to 180°) and transparency (0–100%) independently.
- **Batch Processing:** Applies watermark to entire sequence efficiently.

#### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `images` | IMAGE | Input batch. |
| `watermark` | IMAGE | Watermark image (any size). |
| `mask` | MASK | Optional alpha mask for watermark transparency. |
| `position` | COMBO | 9-position grid preset. |
| `margin_x` / `margin_y` | INT | Offset from edges (-500 to 500). |
| `scale_mode` | COMBO | `percentage`, `fixed`, `fit_width`, or `fit_height`. |
| `scale_factor` | FLOAT | Scale value (interpretation depends on `scale_mode`). |
| `opacity` | FLOAT | Watermark transparency (0–100). |
| `rotation` | INT | Rotation angle (-180° to 180°). |

#### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `watermarked_images` | IMAGE | Batch with applied image watermark. |

---

---

### 🤖 LLM & Vision-Language Utilities

#### 🔹 LlamaCppTextGenerator
Isolated vision-language text generator using GGUF models via `llama-cpp-python`. Each generation runs in a dedicated subprocess, fully protecting ComfyUI from C++ crashes (SIGABRT, CUDA errors). Supports auto-handler detection (Gemma4, Qwen3-VL, Qwen3.5, LLaVA 1.5/1.6, MiniCPM), multi-directory model and system prompt search, automatic vision projector detection, and VRAM-aware execution.

##### ✨ Key Features
- **Process Isolation:** Every generation runs in a separate subprocess — if `llama.cpp` crashes, only the subprocess dies while ComfyUI stays stable.
- **Auto-Handler Detection:** Automatically selects the correct chat handler based on the model filename (`gemma4`, `qwen35`, `qwen3vl`, `llava15`, `llava16`, `minicpmv26`), with a `used_handler` log line revealing the actual choice when `handler_type=auto`.
- **Multi-Directory Model Search:** Scans multiple folders configured in `config.yaml` (`llm.models_path`) with recursive subfolder traversal. Supports absolute and relative paths, with priority based on list order.
- **Automatic MMProj Detection:** Vision projector file is auto-discovered in the main model's folder (priority: `mmproj` → `vision` → `clip`); mmproj files are hidden from the model dropdown.
- **Multi-Directory System Prompts:** Loads system instructions from multiple folders configured in `config.yaml` (`llm.system_prompts_path`) with recursive scanning and first-match priority, or uses inline text.
- **VRAM Management:** `kv_cache_type` (`f16` / `q8_0` / `q4_0`) quantizes the KV-cache to save VRAM; `flash_attn` bypasses SWA-cache issues in Gemma and similar architectures.
- **Metadata Output:** Generates a structured JSON (`{instructions, request, response}`) ready for embedding into image/video metadata.
- **Response Cleaning:** Strips thinking tags, markdown code blocks, self-correction markers, and bullet prefixes for cleaner output.
- **Structured Logging:** `START` block lists all config parameters; `DONE` block reports token usage, generation time, and tokens/sec (whitelist-controlled via `logging.node_class`).
- **Version-Agnostic Handler Init:** Tries both `mmproj_path` (new API) and `clip_model_path` (legacy API) automatically.

##### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `model_path` | COMBO | Main GGUF model file (auto-scanned from all configured directories, mmproj excluded). |
| `handler_type` | COMBO | Architecture selector: `auto`, `gemma4`, `qwen35`, `qwen3vl`, `llava15`, `llava16`, `minicpmv26`. |
| `enable_thinking` | BOOLEAN | Enable thinking mode for supported models (Qwen3.5, Gemma4). Default: `False`. |
| `seed` | INT | Random seed for generation. `control_after_generate` enabled. |
| `system_prompt_file` | COMBO | Optional system prompt file (`.txt`, `.json`, `.md`, `.yaml`). Overrides inline prompt when selected. |
| `system_prompt` | STRING | Inline system instruction text (used when `system_prompt_file` is "none"). |
| `user_prompt` | STRING | The user's query or instruction. |
| `max_tokens` | INT | Maximum tokens to generate (32–16384, step 32). Default: `8192`. |
| `context_length` | INT | Context window size (512–65536, step 32). Default: `32768`. Lower if experiencing partial-GPU-layer crashes. |
| `gpu_layers` | INT | Layers offloaded to GPU (`-1` = all GPU, `0` = CPU-only, manual values 1–200). Default: `-1`. |
| `kv_cache_type` | COMBO | KV-cache precision: `f16`, `q8_0` (recommended for Gemma), `q4_0` (max savings). Default: `q8_0`. |
| `flash_attn` | BOOLEAN | Enable Flash Attention — often bypasses SWA-cache bugs. Default: `True`. |
| `temperature` | FLOAT | Sampling temperature (0.0–2.0). Lower = more deterministic. Default: `0.2`. |
| `top_p` | FLOAT | Nucleus sampling (0.0–1.0). Default: `0.95`. |
| `top_k` | INT | Top-k sampling (0–200). Default: `40`. |
| `min_p` | FLOAT | Min-p sampling (0.0–1.0). Default: `0.05`. |
| `repeat_penalty` | FLOAT | Repetition penalty (1.0–2.0). Default: `1.1`. |
| `present_penalty` | FLOAT | Presence penalty (-2.0–2.0). Default: `0.0`. |
| `frequency_penalty` | FLOAT | Frequency penalty (-2.0–2.0). Default: `0.0`. |
| `image` | IMAGE | *(Optional)* Input image for vision-language tasks. Ignored with a warning if no mmproj is found. |

##### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `response` | STRING | Cleaned generated text response from the LLM. |
| `metadata` | STRING | JSON string: `{"instructions": ..., "request": ..., "response": ...}` — ready for `Image Save With Metadata` or other embedders. |

---

#### 🔹 LlamaPresetLoader
Loads sampling-parameter presets from JSON files stored in one or more configured directories. Presets use a flat JSON format — the hierarchy lives in the filesystem (folders = model categories, filenames = styles). Content-based caching ensures the workflow re-executes only when the selected preset or its file content actually changes.

##### ✨ Key Features
- **Multi-Directory Preset Search:** Scans all folders configured in `config.yaml` (`llm.presets_path`) with recursive subfolder traversal. Supports absolute and relative paths, with priority based on list order.
- **Flat JSON Format:** Preset files contain only sampling parameters plus an optional `description`. Organization is expressed by the folder structure: `qwen3vl/strict.json`, `gemma4/creative.json`.
- **Smart Caching:** Computes an MD5 hash of the selected preset file (`IS_CHANGED`). Re-executes only when the dropdown selection changes or the file is edited on disk; otherwise ComfyUI cache is preserved and no cascading re-execution occurs.
- **Graceful Defaults:** Missing keys inside a preset fall back to safe default values; selecting `none` returns the full default set.
- **Structured Logging:** `START` / `DONE` blocks report the resolved file path and every loaded value (whitelist-controlled via `logging.node_class`).

##### 📥 Input Parameters
| Parameter | Type | Description |
|-----------|------|-------------|
| `preset_file` | COMBO | Preset JSON file (auto-scanned from all configured directories). Select "none" to use defaults. |

##### 📤 Outputs
| Output | Type | Description |
|--------|------|-------------|
| `temperature` | FLOAT | Sampling temperature (0.0–2.0). |
| `top_p` | FLOAT | Nucleus sampling (0.0–1.0). |
| `top_k` | INT | Top-k sampling. |
| `min_p` | FLOAT | Min-p sampling (0.0–1.0). |
| `repeat_penalty` | FLOAT | Repetition penalty (1.0–2.0). |
| `presence_penalty` | FLOAT | Presence penalty (-2.0–2.0). |
| `frequency_penalty` | FLOAT | Frequency penalty (-2.0–2.0). |

##### 📄 Preset File Format (flat JSON)
```json
{
  "temperature": 0.35,
  "top_p": 0.82,
  "top_k": 24,
  "min_p": 0.02,
  "repeat_penalty": 1.10,
  "presence_penalty": 0.0,
  "frequency_penalty": 0.0
}
```

##### 📁 Recommended Folder Structure
```
data/llm/presets/
├── qwen3vl/
│   ├── strict.json        ← строгий стиль для Qwen3-VL
│   └── creative.json      ← креативный стиль
├── qwen35/
│   └── strict.json
└── gemma4/
    └── strict.json
```

> 💡 **Tip:** Connect the preset outputs to the matching sampling inputs of `LlamaCppTextGenerator`. Hardware parameters (`max_tokens`, `context_length`, `gpu_layers`) stay on the generator node — presets control only the sampling "style".


##### ⚠️ Requirements
- Requires `llama-cpp-python` installed with CUDA support for GPU acceleration:
  ```bash
  CMAKE_ARGS="-DGGML_CUDA=on" pip install git+https://github.com/TAO71-AI/llama-cpp-python-JamePeng.git --force-reinstall --no-cache-dir
  ```
- Models must be placed in the models/LLM/ directory.
- MMProj/CLIP models must also be in models/LLM/ and compatible with the chosen handler.


- **Recommended Model Repositories:**
  - [Qwen3.5 Collection](https://huggingface.co/collections/unsloth/qwen35) – Community GGUF Qwen3.5 models (Text & Vision).
  - [Qwen3-VL Collection](https://huggingface.co/collections/Qwen/qwen3-vl) – Official GGUF Qwen3 Vision-Language models (Text & Vision).
  - [HauhauCS Uncensored Models](https://huggingface.co/HauhauCS/models) – Community GGUF Qwen3.5 fine-tuned uncensored variants (Text & Vision).
