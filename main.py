
import os
import shutil
import uuid
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import fitz # Import PyMuPDF
import docx # Import python-docx
import difflib # Import difflib for sequence matching

app = FastAPI()

# Mount static files for the frontend
app.mount("/static", StaticFiles(directory="static"), name="static")

# Helper function to get file extension and check supported types
def get_file_type(filename: str):
    _, ext = os.path.splitext(filename)
    ext = ext.lower()
    if ext == '.pdf':
        return 'pdf'
    elif ext == '.docx':
        return 'docx'
    else:
        return None

# Function to extract text from PDF pages and split into lines
def extract_pdf_pages_text(filepath: str) -> list[list[str]]:
    doc = fitz.open(filepath)
    pages_lines = []
    for page_num in range(doc.page_count):
        page = doc.load_page(page_num)
        page_text = page.get_text()
        # Split page text into lines, filter out empty lines
        lines = [line.strip() for line in page_text.split('\n') if line.strip()]
        if lines:  # Only add pages with content
            pages_lines.append(lines)
    doc.close()
    return pages_lines

# Function to extract text from DOCX paragraphs and split into lines
def extract_docx_paragraphs_text(filepath: str) -> list[list[str]]:
    document = docx.Document(filepath)
    paragraphs_lines = []
    for paragraph in document.paragraphs:
        if paragraph.text.strip(): # Only process non-empty paragraphs
            # Split paragraph into lines
            lines = [line.strip() for line in paragraph.text.split('\n') if line.strip()]
            if lines:
                paragraphs_lines.append(lines)
    return paragraphs_lines

# Function to compute inline diff for a single line (word-level)
def compute_inline_diff(line1: str, line2: str) -> tuple[list[dict], list[dict]]:
    """
    Compute word-level diff between two lines.
    Returns two lists of segments with their status (unchanged, removed, added).
    """
    # Split lines into words (preserving spaces)
    import re
    words1 = re.findall(r'\S+|\s+', line1)
    words2 = re.findall(r'\S+|\s+', line2)
    
    matcher = difflib.SequenceMatcher(None, words1, words2)
    opcodes = matcher.get_opcodes()
    
    segments1 = []
    segments2 = []
    
    for tag, i1, i2, j1, j2 in opcodes:
        if tag == 'equal':
            text = ''.join(words1[i1:i2])
            segments1.append({"status": "unchanged", "text": text})
            segments2.append({"status": "unchanged", "text": text})
        elif tag == 'delete':
            text = ''.join(words1[i1:i2])
            segments1.append({"status": "removed", "text": text})
        elif tag == 'insert':
            text = ''.join(words2[j1:j2])
            segments2.append({"status": "added", "text": text})
        elif tag == 'replace':
            text1 = ''.join(words1[i1:i2])
            text2 = ''.join(words2[j1:j2])
            segments1.append({"status": "removed", "text": text1})
            segments2.append({"status": "added", "text": text2})
    
    return segments1, segments2

# Function to match pages or paragraphs using difflib.SequenceMatcher
# Now works with lists of line lists
def match_pages_or_paragraphs(pages_lines1: list[list[str]], pages_lines2: list[list[str]]) -> list[tuple]:
    # Convert each page/paragraph to a single string for matching (using newline as separator)
    text_list1 = ['\n'.join(lines) for lines in pages_lines1]
    text_list2 = ['\n'.join(lines) for lines in pages_lines2]
    s = difflib.SequenceMatcher(None, text_list1, text_list2)
    return s.get_opcodes()

# Function to generate line-by-line diff results for web display
# Now works with lists of line lists (pages/paragraphs containing lines)
def generate_diff_results(pages_lines1: list[list[str]], pages_lines2: list[list[str]], opcodes: list[tuple]) -> list[dict]:
    diff_results = []

    for tag, i1, i2, j1, j2 in opcodes:
        unit_diff = {
            "type": tag,
            "index1": i1,
            "index2": j1,
            "content1": [],
            "content2": []
        }

        if tag == 'equal':
            # For equal pages/paragraphs, only show if there are lines, but mark as unchanged
            # Actually, for equal content, we might want to skip showing it entirely
            # But let's show it with unchanged status for now
            all_lines1 = []
            all_lines2 = []
            for page_idx in range(i1, i2):
                all_lines1.extend(pages_lines1[page_idx])
            for page_idx in range(j1, j2):
                all_lines2.extend(pages_lines2[page_idx])
            
            # Only show a few lines as context, or skip entirely for equal content
            # For now, let's skip showing equal content to avoid clutter
            # But we'll still create the structure for navigation
            pass  # Skip equal content to reduce clutter
        
        elif tag == 'delete':
            # Collect all lines from deleted pages/paragraphs
            all_lines = []
            for page_idx in range(i1, i2):
                all_lines.extend(pages_lines1[page_idx])
            for line in all_lines:
                unit_diff["content1"].append({"status": "removed", "text": line})
                unit_diff["content2"].append({"status": "empty", "text": ""})
        
        elif tag == 'insert':
            # Collect all lines from inserted pages/paragraphs
            all_lines = []
            for page_idx in range(j1, j2):
                all_lines.extend(pages_lines2[page_idx])
            for line in all_lines:
                unit_diff["content1"].append({"status": "empty", "text": ""})
                unit_diff["content2"].append({"status": "added", "text": line})
        
        elif tag == 'replace':
            # Collect all lines from both sets of pages/paragraphs
            all_lines1 = []
            for page_idx in range(i1, i2):
                all_lines1.extend(pages_lines1[page_idx])
            
            all_lines2 = []
            for page_idx in range(j1, j2):
                all_lines2.extend(pages_lines2[page_idx])
            
            # Use SequenceMatcher for line-by-line comparison
            line_matcher = difflib.SequenceMatcher(None, all_lines1, all_lines2)
            line_opcodes = line_matcher.get_opcodes()
            
            temp_content1 = []
            temp_content2 = []
            
            for line_tag, li1, li2, lj1, lj2 in line_opcodes:
                if line_tag == 'equal':
                    # For equal lines, mark as unchanged
                    for line in all_lines1[li1:li2]:
                        temp_content1.append({"status": "unchanged", "text": line})
                        temp_content2.append({"status": "unchanged", "text": line})
                elif line_tag == 'delete':
                    # Lines only in file1
                    for line in all_lines1[li1:li2]:
                        temp_content1.append({"status": "removed", "text": line})
                        temp_content2.append({"status": "empty", "text": ""})
                elif line_tag == 'insert':
                    # Lines only in file2
                    for line in all_lines2[lj1:lj2]:
                        temp_content1.append({"status": "empty", "text": ""})
                        temp_content2.append({"status": "added", "text": line})
                elif line_tag == 'replace':
                    # Lines that differ - use word-level diff for inline highlighting
                    lines1 = all_lines1[li1:li2]
                    lines2 = all_lines2[lj1:lj2]
                    
                    # Match lines for comparison
                    line_matcher = difflib.SequenceMatcher(None, lines1, lines2)
                    line_match_opcodes = line_matcher.get_opcodes()
                    
                    for match_tag, mi1, mi2, mj1, mj2 in line_match_opcodes:
                        if match_tag == 'equal':
                            # These lines are actually equal (shouldn't happen in replace, but handle it)
                            for line in lines1[mi1:mi2]:
                                temp_content1.append({"status": "unchanged", "text": line})
                                temp_content2.append({"status": "unchanged", "text": line})
                        elif match_tag == 'delete':
                            # Lines only in file1
                            for line in lines1[mi1:mi2]:
                                temp_content1.append({"status": "removed", "text": line})
                                temp_content2.append({"status": "empty", "text": ""})
                        elif match_tag == 'insert':
                            # Lines only in file2
                            for line in lines2[mj1:mj2]:
                                temp_content1.append({"status": "empty", "text": ""})
                                temp_content2.append({"status": "added", "text": line})
                        elif match_tag == 'replace':
                            # Lines that differ - compute inline diff
                            # Try to match lines one by one
                            min_len = min(mi2 - mi1, mj2 - mj1)
                            for idx in range(min_len):
                                line1 = lines1[mi1 + idx]
                                line2 = lines2[mj1 + idx]
                                # Compute inline diff
                                segments1, segments2 = compute_inline_diff(line1, line2)
                                temp_content1.append({"status": "modified", "text": line1, "segments": segments1})
                                temp_content2.append({"status": "modified", "text": line2, "segments": segments2})
                            
                            # Handle remaining lines
                            if mi2 - mi1 > min_len:
                                for line in lines1[mi1 + min_len:mi2]:
                                    temp_content1.append({"status": "removed", "text": line})
                                    temp_content2.append({"status": "empty", "text": ""})
                            if mj2 - mj1 > min_len:
                                for line in lines2[mj1 + min_len:mj2]:
                                    temp_content1.append({"status": "empty", "text": ""})
                                    temp_content2.append({"status": "added", "text": line})

            unit_diff["content1"] = temp_content1
            unit_diff["content2"] = temp_content2

        # Only add to results if there's content to show
        if unit_diff["content1"] or unit_diff["content2"]:
            diff_results.append(unit_diff)
    
    return diff_results

@app.get("/", response_class=HTMLResponse)
async def read_root():
    with open("static/index.html", "r") as f:
        return HTMLResponse(content=f.read())

@app.post("/upload_and_compare")
async def upload_and_compare_files(file1: UploadFile = File(...), file2: UploadFile = File(...)):
    if not os.path.exists("uploads"):
        os.makedirs("uploads")

    file1_type = get_file_type(file1.filename)
    file2_type = get_file_type(file2.filename)

    if not file1_type or not file2_type:
        raise HTTPException(status_code=400, detail="只支持.pdf和.docx文件。")
    if file1_type != file2_type:
        raise HTTPException(status_code=400, detail="两个文件必须是相同格式才能进行比较。")

    # Save files to a temporary directory
    file1_path = os.path.join("uploads", str(uuid.uuid4()) + "_" + file1.filename)
    file2_path = os.path.join("uploads", str(uuid.uuid4()) + "_" + file2.filename)

    with open(file1_path, "wb") as buffer:
        shutil.copyfileobj(file1.file, buffer)
    with open(file2_path, "wb") as buffer:
        shutil.copyfileobj(file2.file, buffer)

    file1_pages_text = []
    file2_pages_text = []

    if file1_type == 'pdf':
        file1_pages_text = extract_pdf_pages_text(file1_path)
        file2_pages_text = extract_pdf_pages_text(file2_path)
    elif file1_type == 'docx':
        file1_pages_text = extract_docx_paragraphs_text(file1_path)
        file2_pages_text = extract_docx_paragraphs_text(file2_path)

    page_match_opcodes = match_pages_or_paragraphs(file1_pages_text, file2_pages_text)

    final_diff_results = generate_diff_results(file1_pages_text, file2_pages_text, page_match_opcodes)

    # Calculate total lines for statistics
    file1_total_lines = sum(len(lines) for lines in file1_pages_text)
    file2_total_lines = sum(len(lines) for lines in file2_pages_text)

    return {
        "message": "文件上传、格式检测、文本提取、页面匹配和差异比较均已完成。",
        "file1_name": file1.filename,
        "file2_name": file2.filename,
        "file_type": file1_type,
        "file1_extracted_units": len(file1_pages_text),
        "file2_extracted_units": len(file2_pages_text),
        "file1_total_lines": file1_total_lines,
        "file2_total_lines": file2_total_lines,
        "diff_results": final_diff_results
    }

