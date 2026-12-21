import os
import re
from urllib.parse import quote

from pypdf import PdfReader


CITATION_PATTERN = re.compile(r"\(([^()\n]+),\s*p\.\s*(\d+)\)", re.IGNORECASE)
DEFAULT_LIBRARY_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "fisca",
)


def line_range(page_text, passage):
    normalized_lines = []
    line_numbers = []
    for line_number, line in enumerate(page_text.splitlines(), start=1):
        normalized_line = " ".join(line.split())
        if not normalized_line:
            continue
        if normalized_lines:
            normalized_lines.append(" ")
            line_numbers.append(line_number)
        normalized_lines.extend(normalized_line)
        line_numbers.extend([line_number] * len(normalized_line))

    normalized_page = "".join(normalized_lines)
    normalized_passage = " ".join(passage.split())
    if not normalized_page or not normalized_passage:
        return None

    start = normalized_page.find(normalized_passage)
    if start < 0:
        for prefix_length in (200, 120, 60):
            prefix = normalized_passage[:prefix_length]
            start = normalized_page.find(prefix)
            if start >= 0:
                end = start + len(prefix) - 1
                return line_numbers[start], line_numbers[end]
        return None

    end = start + len(normalized_passage) - 1
    return line_numbers[start], line_numbers[end]


def linkify_citations(answer, hits, library_dir=DEFAULT_LIBRARY_DIR):
    hit_text = {}
    for hit in hits:
        text, source, page = hit[:3]
        hit_text.setdefault((source, str(page)), text)
    if not hit_text:
        return answer

    library_path = os.path.realpath(library_dir)
    readers = {}
    page_texts = {}

    def replace_citation(match):
        source = match.group(1).strip()
        page_label = match.group(2)
        key = (source, page_label)
        if key not in hit_text or os.path.basename(source) != source:
            return match.group(0)

        pdf_path = os.path.realpath(os.path.join(library_path, source))
        if os.path.commonpath([library_path, pdf_path]) != library_path:
            return match.group(0)
        if not os.path.isfile(pdf_path):
            return f"{match.group(0)} (PDF introuvable)"

        page_number = int(page_label)
        if pdf_path not in readers:
            readers[pdf_path] = PdfReader(pdf_path)
        reader = readers[pdf_path]
        if page_number < 1 or page_number > len(reader.pages):
            return f"{match.group(0)} (page introuvable)"

        page_key = (pdf_path, page_number)
        if page_key not in page_texts:
            page_texts[page_key] = reader.pages[page_number - 1].extract_text() or ""
        lines = line_range(page_texts[page_key], hit_text[key])

        safe_name = source.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")
        label = f"{safe_name}, p. {page_label}"
        if lines:
            start_line, end_line = lines
            line_label = (
                f"ligne {start_line}"
                if start_line == end_line else
                f"lignes {start_line}-{end_line}"
            )
            label += f", {line_label}"

        url = f"/gradio_api/file={quote(pdf_path, safe='/')}#page={page_number}"
        return f"[{label}]({url})"

    return CITATION_PATTERN.sub(replace_citation, answer)
