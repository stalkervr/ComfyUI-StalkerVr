from pathlib import Path
from typing import NamedTuple

from ...common.constants import CATEGORY_PREFIX
from ...common.logger import LogEntry, log

# Extensions understood by the text directory loaders (.md enables Markdown files).
FILE_EXTENSIONS = [".txt", ".json", ".info", ".meta", ".log", ".md"]

# Sentinel index: keep the historical behaviour of returning every loaded entry.
ALL_ENTRIES = -1


class LoadedEntry(NamedTuple):
    """A single loaded item together with the name of the file it came from."""

    content: str
    file_name: str


def _resolve_directory(directory_path: str) -> Path:
    """Validates the configured path and returns it as an absolute directory path."""
    if not directory_path or not directory_path.strip():
        raise ValueError("Directory path is required")

    dir_path = Path(directory_path).expanduser().resolve()
    if not dir_path.exists():
        raise FileNotFoundError(f"Directory not found: {dir_path}")

    if not dir_path.is_dir():
        raise ValueError(f"Path is not a directory: {dir_path}")

    return dir_path


def _collect_entries(directory_path: str, extension: str, mode: str, sort_by: str,
                     separator: str, node_class: str) -> list[LoadedEntry]:
    """
    Reads every matching file in the directory and returns content items with
    aligned source file names.

    In "split" mode a file can produce several items, and each item keeps the
    name of the file it was taken from, so the two output lists always match
    element by element.
    """
    dir_path = _resolve_directory(directory_path)

    files = [f for f in dir_path.iterdir() if f.is_file() and f.suffix.lower() == extension.lower()]

    if not files:
        log(LogEntry(node_class=node_class, title="No files found",
                     details={"Path": str(dir_path), "Ext": extension}))
        return []

    if sort_by == "date":
        files.sort(key=lambda f: f.stat().st_mtime)
    else:
        files.sort(key=lambda f: f.name)

    entries: list[LoadedEntry] = []

    for file_path in files:
        try:
            content = file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            log(LogEntry(node_class=node_class, title="Skipped file",
                         details={"File": file_path.name, "Error": str(exc)}))
            continue

        if mode == "split" and separator:
            for part in content.split(separator):
                entries.append(LoadedEntry(content=part, file_name=file_path.name))
        else:
            entries.append(LoadedEntry(content=content, file_name=file_path.name))

    log(LogEntry(
        node_class=node_class,
        title="Loaded files",
        details={"Count": len(files), "Mode": mode, "Total Items": len(entries)}
    ))

    return entries


class TextLoadFromDirectory:
    """
    TextLoadFromDirectory
    ---------------------
    Loads every file with the selected extension from a directory. Returns a list
    of contents and a parallel list of source file names.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "directory_path": ("STRING", {
                    "default": "",
                    "tooltip": "Path to the directory containing text files"
                }),
                "extension": (FILE_EXTENSIONS, {"default": ".txt"}),
                "mode": (["single", "split"], {
                    "default": "single",
                    "tooltip": "Single: one string per file. Split: divide all content by separator into a flat list."
                }),
                "sort_by": (["name", "date"], {
                    "default": "name",
                    "tooltip": "Sort order for processing files"
                }),
            },
            "optional": {
                "separator": ("STRING", {
                    "default": "\n--\n",
                    "tooltip": "Delimiter used to split text in 'split' mode"
                }),
            },
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("text", "file_name")
    FUNCTION = "load_texts"
    CATEGORY = f"{CATEGORY_PREFIX}/Text"
    OUTPUT_IS_LIST = (True, True)

    def load_texts(self, directory_path, extension, mode="single", sort_by="name", separator="\n--\n"):
        """Returns (contents, file_names) where both lists share the same order and length."""
        entries = _collect_entries(directory_path, extension, mode, sort_by, separator,
                                   node_class="TextLoadFromDirectory")
        return ([entry.content for entry in entries],
                [entry.file_name for entry in entries])


class TextLoadFromDirectoryList:
    """
    TextLoadFromDirectoryList
    -------------------------
    Same loading rules as TextLoadFromDirectory, but every input is handled as a
    single value. Without an index it returns the whole lists; with an index it
    returns the content and the file name of one entry.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "directory_path": ("STRING", {
                    "default": "",
                    "tooltip": "Path to the directory containing text files"
                }),
                "extension": (FILE_EXTENSIONS, {"default": ".txt"}),
                "mode": (["single", "split"], {
                    "default": "single",
                    "tooltip": "Single: one string per file. Split: divide all content by separator into a flat list."
                }),
                "sort_by": (["name", "date"], {
                    "default": "name",
                    "tooltip": "Sort order for processing files"
                }),
            },
            "optional": {
                "separator": ("STRING", {
                    "default": "\n--\n",
                    "tooltip": "Delimiter used to split text in 'split' mode"
                }),
                "index": ("INT", {
                    "default": ALL_ENTRIES,
                    "min": ALL_ENTRIES,
                    "step": 1,
                    "tooltip": "0-based entry to return. Keep -1 to return all entries as lists."
                }),
            },
        }

    RETURN_TYPES = ("STRING", "STRING", "INT")
    RETURN_NAMES = ("text", "file_name", "item_count")
    FUNCTION = "load_texts"
    CATEGORY = f"{CATEGORY_PREFIX}/Text"
    # OUTPUT_IS_LIST is intentionally not set: this node passes one value per output,
    # a list when index is -1 and a plain string when an entry is selected by index.

    def load_texts(self, directory_path, extension, mode="single", sort_by="name",
                   separator="\n--\n", index=ALL_ENTRIES):
        """
        Returns (contents, file_names) for every entry when index is negative,
        otherwise (content, file_name) of the single selected entry.

        The third output is always the total number of loaded entries, which lets
        the count drive loop iterations.
        """
        entries = _collect_entries(directory_path, extension, mode, sort_by, separator,
                                   node_class="TextLoadFromDirectoryList")
        item_count = len(entries)

        if index is None or index < 0:
            return ([entry.content for entry in entries],
                    [entry.file_name for entry in entries],
                    item_count)

        if index >= len(entries):
            raise ValueError(f"Index {index} is out of range: {len(entries)} entries loaded from {directory_path}")

        entry = entries[index]
        return (entry.content, entry.file_name, item_count)
