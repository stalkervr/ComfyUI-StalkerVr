## [Unreleased]

### 🗑️ Removed & Renamed - Node Cleanup (Issue #33)
- **Removed nodes**: `Images LoadWithMetadata` (`ImagesLoadWithMetadata`) and `Text LoadFromDirectory` (`TextLoadFromDirectory`). The `(List)` variants keep the same loading rules, so graphs that used the removed nodes must be re-wired to **Load Image List** and **Load Text List**.
- **Display name renames only**: the registered class keys stay unchanged, so saved workflows keep loading. `Images LoadWithMetadata (List)` → **Load Image List**, `Image LoadWithMetadata` → **Load Image (Metadata)**, `Image SaveWithMetadata` → **Save Image (Metadata)**, `Text LoadFromDirectory (List)` → **Load Text List**, `Text LoadFromFile` → **Load Text**, `Text SaveToFile` → **Save Text**.
- **Shared implementation**: the duplicated batch-loading body lived in both image directory loaders; after the removal only `ImagesLoadWithMetadataList` implements it, together with the shared static metadata helpers.
- **Logging config**: the `ImagesLoadWithMetadata` and `TextLoadFromDirectory` entries were removed from the `config/config.yaml` logging whitelist; a missing entry keeps that node's logging disabled, so behaviour is unchanged.
- **Tests**: `tests/test_node_contract.py` asserts the new display names and that the removed nodes are absent from both registry tables. The behaviour cases of the removed nodes were dropped and their unique coverage (Markdown extension, `split`-mode name alignment, per-item nested `extract_key`) moved onto the `(List)` nodes.

### 🐛 Fixed - Metadata `extract_key` (Issue #32)
- **Dot-notation in batch loaders**: `Images LoadWithMetadata` and `Images LoadWithMetadata (List)` resolved `extract_key` with a top-level dictionary lookup, so nested paths such as `text_encoder.positive` returned an empty string. Both nodes now walk the key path and return the nested value.
- **One shared implementation**: the key resolution moved into `_extract_metadata_value_static()` and is used by all three image metadata nodes, including `Image LoadWithMetadata`, whose inline traversal behaved the same way before.
- **Output stays `STRING`**: resolved `dict`/`list` leaves are serialized to JSON and scalar values are converted to strings, instead of pushing raw Python objects into a `STRING` socket; a missing path returns an empty string and never raises.
- **Tests**: added `tests/test_metadata_extract_key.py` covering the resolver (empty key, top level, nested, deeply nested, object/list leaves, missing paths, scalars, surrounding whitespace) and both batch loaders reading a `comfy_metadata` chunk from real PNG files in list and index modes.

### ✨ Added - Images Directory Loader (Issue #28)
- **`item_count` output**: `Images LoadWithMetadata (List)` (`ImagesLoadWithMetadataList`) returns a fifth `INT` output with the number of loaded images after `max_images` is applied. Added at the end of `RETURN_TYPES`, so existing links keep working.
- **`index` input**: the same node gained an optional `index` input. `-1` (default) keeps the previous list behaviour; `index >= 0` returns the image tensor, the mask and both metadata strings of a single entry. An out-of-range index raises an error instead of returning empty output.
- **Non-`(List)` variant untouched**: `Images LoadWithMetadata` keeps four list outputs, `OUTPUT_IS_LIST` and no `index` input.
- **Tests**: added `tests/test_image_directory_loaders.py` covering the output contract, the optional `index` widget, list versus single-entry selection, sorted-entry selection by pixel value, mask handling for an alpha PNG, `item_count` with `max_images`, the empty-directory case, the out-of-range error and the unchanged non-`(List)` variant.

### ✨ Added - Text Directory Loader (Issue #29)
- **`item_count` output**: `Text LoadFromDirectory (List)` (`TextLoadFromDirectoryList`) returns a third `INT` output with the total number of loaded entries (files in `single` mode, separator-delimited parts in `split` mode). Added at the end of `RETURN_TYPES`, so existing links keep working.
- **Behaviour**: `item_count` is the total in both modes, including when `index >= 0` returns a single entry, so it can be wired straight into a loop `max_iteration`.
- **Non-`(List)` variant untouched**: `Text LoadFromDirectory` keeps two list outputs, `OUTPUT_IS_LIST` and no `index` input.
- **Tests**: `tests/test_text_directory_loaders.py` extended with the new output contract, count versus list length, `split` and Markdown counts, the zero-count case, the total count with a selected index and the unchanged non-`(List)` variant.

### ✨ Added - VAE Loader (Issue #20)
- **Load VAE** (`VAEModelLoader`, `🎯 Stalkervr/Loaders`): loads a VAE from `models/vae` with the host torch loader and the host VAE class, using the same `vae_name` widget as the standard **Load VAE** node, and adds a second `STRING` output `vae_name` with the file name of the loaded VAE (folder part removed, for example `flux/ae.safetensors` → `ae.safetensors`). The host invalid-VAE check is kept, so broken files fail immediately.
- **Tests**: added `tests/test_vae_model_loader.py` covering registration, output contract, folder-driven file list, folder-qualified input versus file-name output, state dict and metadata forwarding, the invalid-VAE error and the error raised for a missing file.

### ✨ Added - Text Encoder Loader (Issue #19)
- **Load CLIP** (`TextEncoderLoader`, `🎯 Stalkervr/Loaders`): loads an encoder from `models/text_encoders` through the host CLIP loader with the same `clip_name` / `type` / `device` widgets as the standard **Load CLIP** node, and adds a second `STRING` output `clip_name` with the file name of the loaded encoder (folder part removed, for example `qwen/qwen_3_4b.safetensors` → `qwen_3_4b.safetensors`). The `type` option list is built at runtime from the host `comfy.sd.CLIPType` enum, so it follows ComfyUI updates.
- **Tests**: added `tests/test_text_encoder_loader.py` covering registration, output contract, folder-driven model list, folder-qualified input versus file-name output, host enum alignment, encoder type mapping with host-like fallback, `cpu` device model options and the error raised for a missing encoder file.

### ✨ Added - Diffusion Model Loader (Issue #18)
- **Load Diffusion Model** (`DiffusionModelLoader`, `🎯 Stalkervr/Loaders`): loads a model from `models/diffusion_models` through the host loader with the same `unet_name` / `weight_dtype` widgets as the standard **Load Diffusion Model** node, and adds a second `STRING` output `model_name` with the file name of the loaded model (folder part removed, for example `qwen/z_image_turbo_bf16.safetensors` → `z_image_turbo_bf16.safetensors`).
- **Tests**: added `tests/test_diffusion_model_loader.py` covering registration, output contract, the widget option set, folder-qualified input versus file-name output, `fp8` model options and the error raised for a missing model file.

### ✨ Added - Text Directory Loaders (Issue #11)
- **Markdown support**: `Text LoadFromDirectory` and `Text LoadFromDirectory (List)` now also load `.md` files; the `extension` list is `.txt`, `.json`, `.info`, `.meta`, `.log`, `.md`.
- **`file_name` output**: both nodes return a second `STRING` output with the source file name of every loaded item, aligned element by element with `text` (the name is repeated for each part in `split` mode). Added at the end of `RETURN_TYPES`, so existing links keep working.
- **`index` input for the List variant**: `Text LoadFromDirectory (List)` gained an optional `index` input. `-1` (default) keeps the previous list behaviour; `index >= 0` returns the content and file name of one entry. An out-of-range index raises an error instead of returning empty output.
- **Tests**: added `tests/test_text_directory_loaders.py` covering extension handling, name/content alignment, `split` mode and index selection.

### 🗑️ Removed - Wan 2.2 Ecosystem (Issue #9)
- **Wan Video Lora CivitAI Downloader**, **Wan Video LoRA Pair Creator**, **Wan Video LoRA Pair Select**, **Wan Video Enhance Motion Advanced KJ**, **Wan Video Enhance Motion Advanced**: the Wan 2.2 model is no longer used, so every Wan node implementation and its registry entry was removed.
- **Wan LoRA folder registration**: `loras/wan_loras` is no longer registered with the ComfyUI path resolver and is no longer created on import (`common/constants.py`). Files already present under `models/loras/wan_loras/` are left untouched.
- **CivitAI API key**: the `civitai:` block was removed from `config/secrets.yaml.example`, the API key setup section was removed from the README, and the `WanVideoEnhanceMotionAdvancedKJ` entry was removed from the `config/config.yaml` logging list.
- **Calculate Frame Count**: kept as a general-purpose utility, moved to `nodes/utils/calculate_frame_count.py` and re-categorised under `Utils`. The registered node name `CalculateFrameCount` is unchanged, so existing workflows keep working.

### ✨ Added - Wan 2.2 Ecosystem
- **Wan Video Lora CivitAI Downloader**: Fetches paired high/low noise LoRAs with auto-metadata generation and skip-if-exists caching.
- **Wan Video LoRA Pair Creator**: Converts existing LoRAs into structured Wan pairs with `lora.json` and overwrite protection.
- **Wan Video LoRA Pair Select**: Dropdown selector with chaining support, trigger word merging, and live UI metadata display.
- **Wan Video Enhance Motion Advanced KJ**: Motion amplification for `WANVIDIMAGE_EMBEDS` with PainterI2V algorithm and color drift protection.
- **Wan Video Enhance Motion Advanced**: Dual-output motion enhancement for `CONDITIONING`/`LATENT` designed for high/low noise dual-sampler workflows.

### 🛠 Added - Core Utilities & Workflow Tools
- **Logger**: Wildcard passthrough node with structured console logging, custom colors, and force-execution (`IS_CHANGED=NaN`).
- **Switch Any**: Lazy-evaluation conditional router that skips processing for unselected branches.
- **Calculate Frame Count**: Precise frame counter (`duration * fps + 1`) with bounded inputs and inline tooltips.
- **Current Date Time**: Real-time timestamp generator with cascading precision (auto-enables hours/minutes/seconds).
- **Config Manager & Constants**: Secure split-config system (`secrets.yaml` + `config.yaml`), centralized path registration, and shared category prefixes.
- **Custom Types Module**: Extracted `Everything` wildcard type for reusable cross-node compatibility.

### 🧩 Added - JSON Utilities
- **Json Builder**: Dynamic key-value construction with nested dot-notation support and JS-driven dynamic inputs.
- **Json Pair Input**: Smart input node with automatic type detection (JSON/Bool/Num/String) and wildcard passthrough.
- **Json Path Loader**: Batch directory scanner with sorting, limiting, and forced fresh-scan execution (`IS_CHANGED=random`).
- **Json Serialize / Deserialize Object**: Bidirectional batch conversion between Python objects and JSON strings with ComfyUI list output support.
- **Json Format / Minify**: Pretty-printing and compacting tools with configurable ASCII escaping, key sorting, and error fallback modes.
- **Json Field Value Extractor**: Precise value retrieval using dot notation with strict type preservation.
- **Json Field Remover**: Safe deletion of multiple fields by pipe-separated paths with graceful missing-key handling.
- **Json Field Replace Extend**: Dynamic field updates with smart casting, dot/array navigation, and optional value concatenation. Now accepts any data type via Wildcard input (strings, lists, dicts, numbers, booleans, null) with smart list concatenation in extend mode.
- **Json Prompt To Text Prompt**: Recursive flattener that converts JSON structures into clean, punctuated text prompts with newline toggling.

### 🔤 Added - String & Text Utilities
- **String Builder**: Dynamic text concatenation with configurable separators, newline injection, and JS-driven input scaling.
- **String Wrapper**: Prefix/suffix wrapping with intelligent whitespace handling and empty-segment filtering.
- **String Normalize**: Universal whitespace normalizer that collapses line breaks and multiple spaces into single delimiters.
- **Text SaveToFile**: Structured text saver with project-based paths, optional date folders, and dual write modes (unique numbered files or single-file append with custom separators).
- **Text LoadFromFile**: Reads text from a single file with support for splitting content into a list of strings via custom separators.
- **Text LoadFromDirectory**: Scans a folder for text files and loads content either as a per-file list or a flat merged list of all entries.
- **Text Find And Replace**: Advanced substitution tool supporting batch replacements via pipe separator and Regular Expressions.
- **Text Keyword Checker**: Scans text for specific keywords/phrases and returns a boolean flag for conditional workflow routing. Empty text is now treated as a valid input (returns `False`) instead of skipping execution.
- **Text Wrapper Batch**: Applies common prefix and suffix to every string in a batch, ideal for formatting prompt lists.

### 🖼️ Added - Image Utilities
- **Image Grid Cropper**: Splits images into fixed-size grids with automatic edge padding, native batch processing, and optional sequential disk export.
- **Image Crop**: Margin-based cropping with optional bilinear size restoration and `[B, H, W, C]` batch support.
- **Image Ratio Resizer**: Aspect-ratio enforcement using cover-mode center cropping, auto-orientation detection, and preset/custom ratios.
- **Image Get Size**: Zero-overhead dimension extractor with optional image input, returning width, height, resolution, and the original image for chaining.
- **Image Desired Resolution**: WAN/BiRefNet-optimized resizer with 16-pixel alignment, aspect-ratio preservation, and dimension-only fallback mode.
- **Images Load With Metadata**: Batch directory loader with universal format support, EXIF/PNG metadata extraction, alpha mask generation, smart type conversion, and configurable image count limit.
- **Image Load With Metadata**: Single-image loader with direct file metadata extraction ensuring data accuracy on every execution.
- **Image Save With Metadata**: High-reliability PNG archiver with embedded JSON metadata, workflow preservation, sequential numbering, caption export toggle, and compression control.
- **Image Resolution Calculator**: Calculates optimal dimensions from megapixels and aspect ratio with pixel alignment; includes a raw `aspect_ratio` string output and a new `prev_aspect_ratio` input for chaining multiple calculators with priority: `custom_ratio` → `prev_aspect_ratio` → `preset`.

###  Added - IO & File Management Utilities
- **FormatDatePath**: Real-time path generator with custom `%date:FORMAT%` token parsing and forced workflow re-execution for dynamic timestamping.
- **FileSavePath**: Hierarchical path builder with optional date partitioning toggle. Assembles `{root}/{project}/{type}/` and appends `{YYYY-MM-DD}` only if enabled.

###  Added - LoRA Management Utilities
- **Lora Select**: Pure container-based LoRA selector that packs file data and strength parameters without modifying models. Supports chainable architecture via `prev_lora` input. Now focused solely on data packing — name strings and logging moved to apply nodes.
- **Lora Select Batch**: Batch LoRA selector with 5 independent slots (name/strength/enable each). Merges all selected LoRAs into a single container chain, fully compatible with `LoraSelect` chaining.
- **Lora Apply**: Pure technical applier that injects pre-configured LoRA containers into Model/CLIP pairs. Uses base-model caching to prevent duplicate application. Now features structured `log_start`/`log_end` reporting and a new `applied_loras` output (list of `name | strength` strings) for metadata tracking.
- **Lora Apply Model Only**: New node that applies LoRA chains to MODEL only without touching CLIP. Ideal for workflows with separate text-encoder handling. Includes the same structured logging and `applied_loras` output.

### 📜 Added - YAML Prompt Utilities
- **YAML Save Prompt**: Saves positive/negative prompts to a hierarchical YAML database with person/type/group/sub-group nesting, toggle-controlled writing, whitespace normalization, and corruption-safe fallback.
- **YAML Load Prompt**: Loads synchronized positive/negative prompt lists from YAML with hierarchical path resolution, optional name filtering, result limiting, and force-refresh execution for real-time database reads.

### 🧩 Added - Production & Watermark Utilities
- **Save Video With Metadata**: Encodes image batches to MP4 with embedded standard metadata tags and optional cover image attachment. Supports lossless/high/medium quality presets, FFmpeg fast-start optimization, and dynamic tag injection.
- **Generate Creation Time**: Produces validated ISO-formatted timestamps for video metadata. Supports real-time generation or custom input with strict format checking and forced refresh execution.
- **Text Watermark**: Adds customizable text overlays with automatic RTL language support, dimension-based auto-scaling, and precise 3×3 positioning. Features horizontal/vertical orientation, BiDi algorithm integration, and adjustable opacity/stroke rendering.
- **Image Watermark**: Overlays image watermarks with multiple scaling modes (`percentage`, `fixed`, `fit_width`, `fit_height`), 9-point grid positioning, rotation, and opacity control. Supports external alpha masks and native batch processing.

### 🤖 Added - LLM & Vision-Language Utilities
- **LlamaCppTextGenerator**: Local GGUF-based vision-language text generator with full process isolation — each generation runs in a dedicated subprocess, protecting ComfyUI from C++ crashes (SIGABRT, CUDA errors). Features:
  - Multi-directory model search via `llm.models_path` config (list of absolute/relative paths) with recursive scanning.
  - Automatic mmproj (vision projector) detection from the main model's folder (priority: `mmproj` → `vision` → `clip`); mmproj files are hidden from the model dropdown.
  - Multi-directory system prompt loading via `llm.system_prompts_path` config (list of absolute/relative paths) with recursive scanning and first-match priority.
  - VRAM management via `kv_cache_type` (`f16`/`q8_0`/`q4_0`) and `flash_attn` to solve SWA-cache issues in Gemma and similar architectures.
  - New `metadata` output: JSON structure `{instructions, request, response}` ready for embedding into image/video metadata.
  - `used_handler` log line revealing the actual handler when `handler_type=auto`.
  - Version-agnostic handler initialization (tries both `mmproj_path` and `clip_model_path` for old/new llama-cpp-python).
  - Auto-handler detection (Qwen3-VL, Qwen3.5, Gemma4, LLaVA 1.5/1.6, MiniCPM), file-based system prompt management, response cleaning (thinking tags, code fences, bullet prefixes), and structured `START`/`DONE` logging with token throughput.

### 🧹 Removed - Dead Code Cleanup
- **LlamaCppTextGeneratorV3**: Removed the unregistered `nodes/llm/llama_cpp_text_generator_v3.py` prototype. It was never exposed in `NODE_CLASS_MAPPINGS` and duplicated the production `LlamaCppTextGenerator` (which keeps using the shared `llama_cpp_worker.py` subprocess).
- **Metadata Cache frontend extension**: Removed `web/metadata_cache.js`. It POSTed to `/stalker/metadata_cache`, which has no server route on the Python side, so every call failed with 404. `json_builder.js` and `string_builder.js` remain.
- **Empty `nodes/io` package**: Removed the leftover `nodes/io/__init__.py`; the `/IO` category nodes (`FormatDatePath`, `FileSavePath`) live in `nodes/utils/`.
- **Stale module headers**: Fixed outdated `# nodes/utils/...` path comments in `common/__init__.py` and `common/fonts.py`.
- **Secrets ignore path**: `.gitignore` now ignores `config/secrets.yaml` (the path actually loaded by `ConfigManager`) instead of the unused `data/secrets.yaml`.
