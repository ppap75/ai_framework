import os
import pickle
import shutil
from azure.ai.formrecognizer import DocumentAnalysisClient
from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import AnalyzeDocumentRequest, AnalyzeResult

from azure.core.credentials import AzureKeyCredential
import pandas as pd

class AzurePDFOCR_Invoice:
    def __init__(self, pdf_path, endpoint, key, is_one_page=True):
        self.pdf_path = pdf_path
        self.pdf_name = os.path.splitext(os.path.basename(pdf_path))[0]
        self.output_dir = os.path.join(os.path.dirname(pdf_path), f"{self.pdf_name}_OCR")
        self.pkl_path = os.path.join(self.output_dir, f"{self.pdf_name}_layout_result.pkl")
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

    def extract_text(self):
        ocr_res = pickle.load(open(self.pkl_path, "rb"))
        res = ocr_res.content
        return res

    def run(self):
        # Step 1: OCR and save pickle
        analysis_result = self.analyze_layout()
        self.save_pickle(analysis_result, self.pkl_path)

        # Step 2: Extract text lines or pages
        text_path = os.path.join(self.output_dir, f"{self.pdf_name}_extracted_text.txt")


        print(f"OCR complete. Output saved in folder: {self.output_dir}")


# # Usage example:
# # Set these in your .env file:
# # AZURE_DOCUMENT_INTELLIGENCE_KEY=your_key_here
# # AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT=your_endpoint_here
#
# import os
# from dotenv import load_dotenv
# load_dotenv()
#
# ocr_key = os.getenv("AZURE_DOCUMENT_INTELLIGENCE_KEY")
# ocr_endpoint = os.getenv("AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT")
# invoice_path = r"C:\temp\inv\test\Factuur_176657930.pdf"
# ocr = AzurePDFOCR_Invoice(invoice_path, ocr_endpoint, ocr_key)
# ocr.run()
# ocred_text = ocr.extract_text()
# print(ocred_text)

# Before running the sample:

#    pip install --pre azure-ai-projects>=2.0.0b1

#    pip install azure-identity


def get_agent():
    from azure.identity import ClientSecretCredential
    from azure.ai.projects import AIProjectClient
    from dotenv import load_dotenv
    import os
    load_dotenv()
    credential = ClientSecretCredential(
        tenant_id=os.getenv("AZURE_TENANT_ID"),
        client_id=os.getenv("AZURE_CLIENT_ID"),
        client_secret=os.getenv("AZURE_CLIENT_SECRET")
    )
    # Use the endpoint from your resource
    project_client = AIProjectClient(
        endpoint="https://ppap-base-resource.services.ai.azure.com/api/projects/ppap_base",
        credential=credential
    )
    print("Connected!")
    # Correct method: list() not list_agents()
    agents = project_client.agents.list()
    print(f"✓ Found {len(list(agents))} agents:")
    print("Fetching agents...")
    # Get the agents
    agents_iterator = project_client.agents.list()
    # Debug: Print the type and content
    print(f"Type of agents: {type(agents_iterator)}")
    # Convert to list to see what we have
    agents_list = list(agents_iterator)
    print(f"Number of agents: {len(agents_list)}")
    print(f"Agents list: {agents_list}")

    res=None
    # Try to iterate
    if agents_list:

        for i, agent in enumerate(agents_list):

            if hasattr(agent, 'id') and agent.id =="ppap-invoice-agent":
                res=agent

    return res




def call_azure_agent(user_message: str, agent_id: str):
    import os
    import time
    from azure.identity import ClientSecretCredential
    from azure.ai.projects import AIProjectClient
    from dotenv import load_dotenv

    load_dotenv()

    """Call an Azure AI Agent using Service Principal authentication"""

    # Authenticate with Service Principal
    credential = ClientSecretCredential(
        tenant_id=os.getenv("AZURE_TENANT_ID"),
        client_id=os.getenv("AZURE_CLIENT_ID"),
        client_secret=os.getenv("AZURE_CLIENT_SECRET")
    )
    # Use the endpoint from your resource
    project_client = AIProjectClient(
        endpoint="https://ppap-base-resource.services.ai.azure.com/api/projects/ppap_base",
        credential=credential
    )

    # Get an existing agent

    agent = project_client.agents.get(agent_name=agent_id)

    print(f"Retrieved agent: {agent.name}")

    openai_client = project_client.get_openai_client()

    # Reference the agent to get a response

    response = openai_client.responses.create(

        input=[{"role": "user", "content": user_message}],

        extra_body={"agent": {"name": agent.name, "type": "agent_reference"}},

    )

    print(f"Response output: {response.output_text}")




my_agent=get_agent()

if my_agent is None:
    print("Agent not found.")
else:
    print(f"Agent found: {my_agent.name} with ID: {my_agent.id}")



    # Call the agent
message = """
Media Markt® ® BTW-Nr .: Telefoon: MM Online Nederland Wilhelminakade 161 NL 3072 AP Rotterdam NL821222296B01 088 4640464 Factuur Klantgevens Panagiotis Papaporfyriou Van Leijenberghlaan 4E 1082 GM Amsterdam NL BTW-Nr. N.v.t. Voorgaand document Betaalwijze N.v.t. Online betaling Factuurnummer Online bestelnummer 8100949875 176657930 Factuurdatum Bezorgwijze 13.02.2023 Bezorging aan huis Besteldatum 07.02.2023 Pos. Artikelnummer Beschrijving Aantal BTW Stuksprijs Totaal 1 1672471 SAMSUNG WD90T984ASE/S2 1 21,00% 1.199,00 EUR 1.199,00 EUR 2 1686289 POWER SERVICE ALL-IN INSTALLATIE WASSEN EN DROGEN 1 21,00% 59,95 EUR 59,95 EUR BTW BTW-grondslag BTW-bedrag Totaal Totaal 1.258,95 EUR 21,00% 1.040,46 EUR 218,49 EUR 1.258,95 EUR Restbedrag 0,00 EUR Totaalbedrag is inclusief BTW en eventuele thuiskopieheffing Pagina 1 van 1 MM Online Nederland KvK Nummer: 24471203 Banknaam: ING IBAN: NL12INGB0656644699 BIC: INGBNL2AXXX Media Markt® ® BTW-Nr .: Telefoon: MM Online Nederland Wilhelminakade 161 NL 3072 AP Rotterdam NL821222296B01 088 4640464 Factuur Klantgevens Panagiotis Papaporfyriou Van Leijenberghlaan 4E 1082 GM Amsterdam NL BTW-Nr. N.v.t. Voorgaand document Betaalwijze N.v.t. Online betaling Factuurnummer Online bestelnummer 8100950208 176657930 Factuurdatum Bezorgwijze 13.02.2023 Bezorging aan huis Besteldatum 07.02.2023 Pos. Artikelnummer Beschrijving Aantal BTW Stuksprijs Totaal 1 1170668 SCANPART ANTI VIBRATIEMAT 60X60X0,8 ZW 1 21,00% 16,99 EUR 16,99 EUR 2 Service Surcharges 1 21,00% 15,00 EUR 15,00 EUR BTW BTW-grondslag BTW-bedrag Totaal Totaal 31,99 EUR 21,00% 26,44 EUR 5,55 EUR 31,99 EUR Restbedrag 0,00 EUR Totaalbedrag is inclusief BTW en eventuele thuiskopieheffing Pagina 1 van 1 MM Online Nederland KvK Nummer: 24471203 Banknaam: ING IBAN: NL12INGB0656644699 BIC: INGBNL2AXXX
"""
response = call_azure_agent(
        user_message=message,
        agent_id=my_agent.id
    )

print("\n" + "=" * 50)
print(f"🤖 Agent Response:\n{response}")





