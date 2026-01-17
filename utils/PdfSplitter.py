import os
import shutil
from PyPDF2 import PdfReader, PdfWriter


class PDFSplitter:
    def __init__(self, pdf_path: str):
        self.pdf_path = pdf_path
        self.pdf_name = os.path.splitext(os.path.basename(pdf_path))[0]
        self.output_dir = os.path.join(os.path.dirname(pdf_path), self.pdf_name)

    def split_to_single_pages(self):
        # Delete output folder if exists
        if os.path.exists(self.output_dir):
            shutil.rmtree(self.output_dir)
        os.makedirs(self.output_dir, exist_ok=True)

        reader = PdfReader(self.pdf_path)
        total_pages = len(reader.pages)

        for i in range(total_pages):
            writer = PdfWriter()
            writer.add_page(reader.pages[i])

            # Pad page number to 3 digits
            page_num_str = f"{i + 1:03}"
            output_path = os.path.join(self.output_dir, f"{self.pdf_name}_page_{page_num_str}.pdf")

            with open(output_path, "wb") as out_pdf:
                writer.write(out_pdf)

        print(f"Split {total_pages} pages into folder: {self.output_dir}")