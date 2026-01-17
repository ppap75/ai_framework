import os
import pickle
import shutil
from azure.ai.formrecognizer import DocumentAnalysisClient
from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import AnalyzeDocumentRequest, AnalyzeResult

from azure.core.credentials import AzureKeyCredential
import pandas as pd

class AzurePDFOCR:
    def __init__(self, pdf_path, endpoint, key, is_one_page=True):
        self.pdf_path = pdf_path
        self.pdf_name = os.path.splitext(os.path.basename(pdf_path))[0]
        self.output_dir = os.path.join(os.path.dirname(pdf_path), f"{self.pdf_name}_OCR")
        self.endpoint = endpoint
        self.key = key
        self.is_one_page = is_one_page
        self.client = DocumentIntelligenceClient(endpoint=self.endpoint, credential=AzureKeyCredential(self.key))

        # Delete output folder if exists
        if os.path.exists(self.output_dir):
            shutil.rmtree(self.output_dir)
        os.makedirs(self.output_dir, exist_ok=True)

    def analyze_layout(self):
        with open(self.pdf_path, "rb") as f:
            poller = self.client.begin_analyze_document("prebuilt-layout", AnalyzeDocumentRequest(bytes_source=f.read()))
            result = poller.result()
        return result

    def save_pickle(self, obj, filename):
        path = os.path.join(self.output_dir, filename)
        with open(path, "wb") as f:
            pickle.dump(obj, f)

    def extract_text_lines(self, analysis_result):
        lines = []
        for page in analysis_result.pages:
            for line in page.lines:
                lines.append(line.content)
        return lines

    def extract_text_pages(self, analysis_result):
        pages = []
        for page in analysis_result.pages:
            pages.append(page.content)
        return pages

    def extract_tables(self, analysis_result):
        tables = []
        for table_idx, table in enumerate(analysis_result.tables):
            data = []
            max_row = max(cell.row_index for cell in table.cells)
            max_col = max(cell.column_index for cell in table.cells)

            # Initialize empty DataFrame with proper shape
            df = pd.DataFrame(index=range(max_row+1), columns=range(max_col+1))

            for cell in table.cells:
                df.iat[cell.row_index, cell.column_index] = cell.content


            tables.append(df)
        return tables

    def extract_tables_with_polygons_and_id(self,result):
        tables_dfs = []

        for table in result.tables:
            n_rows = table.row_count
            n_cols = table.column_count

            data = [[None for _ in range(n_cols)] for _ in range(n_rows)]

            for cell in table.cells:
                r = cell.row_index
                c = cell.column_index

                cell_text = cell.content if hasattr(cell, 'content') else ''

                polygon = []
                if cell.bounding_regions:
                    for br in cell.bounding_regions:
                        pts = br.polygon
                        polygon = [(pts[i], pts[i + 1]) for i in range(0, len(pts), 2)]

                unique_id = f"{r}.{c}"  # row.column identifier

                data[r][c] = [cell_text, polygon, unique_id]

            df = pd.DataFrame(data)
            tables_dfs.append(df)

        return tables_dfs

    def extract_tables_with_polygons(self, analysis_result):
        tables_dfs = []

        # Iterate all tables in the OCR result
        for table in analysis_result.tables:
            # Get number of rows and columns
            n_rows = table.row_count
            n_cols = table.column_count

            # Prepare a 2D list for cell content [value, polygon]
            data = [[None for _ in range(n_cols)] for _ in range(n_rows)]

            for cell in table.cells:
                row_idx = cell.row_index
                col_idx = cell.column_index

                # Extract cell text content
                cell_text = cell.content if hasattr(cell, 'content') else ''

                # Extract polygon points as list of (x, y) tuples
                polygon = []
                if cell.bounding_regions:
                    # Usually one bounding region per cell
                    for br in cell.bounding_regions:
                        # br.polygon is a flat list [x1, y1, x2, y2, ..., xn, yn]
                        pts = br.polygon
                        polygon = [(pts[i], pts[i + 1]) for i in range(0, len(pts), 2)]

                # Assign [value, polygon] to the cell position
                data[row_idx][col_idx] = [cell_text, polygon]

            # Create DataFrame with the data
            df = pd.DataFrame(data)

            tables_dfs.append(df)

        return tables_dfs

    def export_df_to_json(self, df, output_path):
        """
        Export a pandas DataFrame to a JSON file.

        Parameters:
            df (pandas.DataFrame): The DataFrame to export.
            output_path (str): Path including filename where JSON will be saved.
        """
        df.to_json(output_path, orient='records', indent=4, force_ascii=False)

    def run(self):
        # Step 1: OCR and save pickle
        analysis_result = self.analyze_layout()
        self.save_pickle(analysis_result, f"{self.pdf_name}_layout_result.pkl")

        # Step 2: Extract text lines or pages
        text_path = os.path.join(self.output_dir, f"{self.pdf_name}_extracted_text.txt")
        if self.is_one_page:
            lines = self.extract_text_lines(analysis_result)
            with open(text_path, "w", encoding="utf-8") as f:
                for line in lines:
                    f.write(line + "\n")
        else:
            pages = self.extract_text_pages(analysis_result)
            with open(text_path, "w", encoding="utf-8") as f:
                for i,page in enumerate(pages):
                    f.write(f"Page {i:03d} \n")
                    f.write(page + "\n")

        # Step 3: Extract tables and save as pickle per table
        # tables = self.extract_tables(analysis_result)
        tables = self.extract_tables_with_polygons_and_id(analysis_result)
        for idx, df in enumerate(tables, start=1):
            table_file = os.path.join(self.output_dir, f"{self.pdf_name}_tables_{idx:03}.pkl")
            df.to_pickle(table_file)

        print(f"OCR complete. Output saved in folder: {self.output_dir}")
        print(f"Extracted {len(lines)} lines and {len(tables)} tables.")

# Usage example:
# ocr = AzurePDFOCR("path/to/file.pdf", "https://yourendpoint.cognitiveservices.azure.com/", "your_api_key")
# ocr.run()
