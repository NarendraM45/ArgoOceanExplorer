import os
from docx import Document
from docx.shared import Pt
from docx.oxml.ns import qn

def is_binary(file_path):
    """
    Simple heuristic to check if a file is binary.
    Reads a small chunk and checks for null bytes.
    """
    try:
        with open(file_path, 'rb') as f:
            chunk = f.read(1024)
            if b'\0' in chunk:
                return True
    except Exception:
        return True
    return False

def scan_to_docx(root_folder, output_filename="Project_Code_Export.docx"):
    doc = Document()
    
    # Set a title for the document
    doc.add_heading(f'Code Scan: {os.path.basename(os.path.abspath(root_folder))}', 0)
    
    # Folders to always ignore (add more if needed)
    IGNORE_DIRS = {'.git', '__pycache__', 'node_modules', 'venv', 'env', '.idea', '.vscode', 'build', 'dist'}
    
    # Files to ignore (e.g. the script itself, the output file, and common binary extensions)
    IGNORE_FILES = {output_filename, os.path.basename(__file__)}
    BINARY_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.gif', '.ico', '.pdf', '.exe', '.dll', '.so', '.zip', '.tar', '.gz', '.pyc'}

    file_count = 0

    print(f"Scanning folder: {root_folder}...")

    for dirpath, dirnames, filenames in os.walk(root_folder):
        # Modify dirnames in-place to skip ignored directories
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS]

        for filename in filenames:
            if filename in IGNORE_FILES:
                continue
            
            _, ext = os.path.splitext(filename)
            if ext.lower() in BINARY_EXTENSIONS:
                continue

            full_path = os.path.join(dirpath, filename)
            
            # Get path relative to the root folder for the heading
            relative_path = os.path.relpath(full_path, root_folder)

            # Skip if it looks like a binary file (even if extension wasn't caught)
            if is_binary(full_path):
                print(f"Skipping binary file: {relative_path}")
                continue

            try:
                with open(full_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()

                # Add the Heading (Filename + Path)
                doc.add_heading(relative_path, level=1)
                
                # Add the code content
                # We use a distinct style or font if possible, but standard paragraph works
                paragraph = doc.add_paragraph(content)
                
                # Optional: Set font to Courier New (Monospaced) for better readability
                run = paragraph.runs[0] if paragraph.runs else paragraph.add_run(content)
                run.font.name = 'Courier New'
                run._element.rPr.rFonts.set(qn('w:eastAsia'), 'Courier New')
                run.font.size = Pt(9)

                file_count += 1
                print(f"Added: {relative_path}")

            except Exception as e:
                print(f"Could not read {relative_path}: {e}")

    doc.save(output_filename)
    print(f"\nDone! {file_count} files saved to '{output_filename}'")

if __name__ == "__main__":
    # Scans the directory where this script is located.
    # To scan a different folder, replace os.getcwd() with specific path, e.g. "C:/Users/Name/Project"
    scan_to_docx(os.getcwd())