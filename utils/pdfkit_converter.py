"""
Convert HTML files to PDF using pdfkit
Saves PDFs in the same folder as HTML files
"""

import os
import glob
import pdfkit


def convert_html_to_pdf_same_folder(folder_path):
    """
    Convert all HTML files in a folder to PDF using pdfkit
    PDFs are saved in the same folder as the HTML files
    """

    # Configure pdfkit options for better output
    options = {
        'page-size': 'A4',
        'margin-top': '0.75in',
        'margin-right': '0.75in',
        'margin-bottom': '0.75in',
        'margin-left': '0.75in',
        'encoding': "UTF-8",
        'no-outline': None,
        'enable-local-file-access': None,
        'print-media-type': None,
        'disable-smart-shrinking': None,
        'zoom': 1.0
    }

    # Find all HTML files in the folder
    html_pattern = os.path.join(folder_path, "*.html")
    html_files = glob.glob(html_pattern)

    if not html_files:
        print(f"No HTML files found in {folder_path}")
        return

    print(f"Found {len(html_files)} HTML files")
    print("-" * 40)

    successful = 0
    failed = 0

    config = pdfkit.configuration(wkhtmltopdf=r'C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe')

    for html_file in html_files:
        try:
            # Get the base filename without extension
            base_name = os.path.splitext(html_file)[0]
            pdf_file = f"{base_name}.pdf"

            # Convert HTML to PDF
            pdfkit.from_file(html_file, pdf_file, options=options, configuration=config)

            print(f"✅ {os.path.basename(html_file)} → {os.path.basename(pdf_file)}")
            successful += 1

        except Exception as e:
            print(f"❌ Failed to convert {os.path.basename(html_file)}: {str(e)}")
            failed += 1

    print("-" * 40)
    print(f"Conversion complete!")
    print(f"✅ Successful: {successful}")
    print(f"❌ Failed: {failed}")
