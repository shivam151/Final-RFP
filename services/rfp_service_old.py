from services.gemini_client import GeminiClient

gemini_client = GeminiClient()

async def extract_text(file):
    filename = file.filename.lower()
    await file.seek(0)  # Reset file pointer to the beginning
    content = await file.read()
    if filename.endswith(".docx"):
        return extract_docx_text(content)
    elif filename.endswith(".pdf"):
        return extract_pdf_text(content)
    elif filename.endswith(".txt"):
        return extract_txt_text(content)
    else:
        return {"error": "Unsupported file type. Please upload a .docx, .pdf, or .txt file."}

def extract_docx_text(content: bytes):
    return gemini_client.extract_text_from_docx(content)

def extract_pdf_text(content: bytes):
    # You may want to use a temp file or refactor GeminiClient to accept bytes directly
    with open("temp.pdf", "wb") as f:
        f.write(content)
    return gemini_client.extract_text_from_pdf_file("temp.pdf")

def extract_txt_text(content: bytes):
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        text = content.decode("latin-1")
    return {"text": text}

def rfp_breakdown(rfp_text: str):       #2nd step
    return gemini_client.analyze_rfp(rfp_text)

def eligibility_analysis(rfp_text: str, company_profile: str): #3rd step
    return gemini_client.analyze_eligibility(rfp_text, company_profile)

def extract_requirements(rfp_text: str): #4th step
    return gemini_client.extract_requirements(rfp_text)

def generate_tasks(extract_requirements_text: str): #5th step
    return gemini_client.generate_tasks(extract_requirements_text)

def analyze_competitive(rfp_text: str, company_profile: str): #6th step
    return gemini_client.analyze_competitive_landscape(rfp_text, company_profile)

def innovation_assessment(rfp_text: str): #7th step
    return gemini_client.assess_innovation_opportunities(rfp_text)

def executive_briefing(rfp_text: str, company_profile: str): #8th step
    return gemini_client.generate_executive_briefing(rfp_text, company_profile)

def generate_proposal(              #9th step
    rfp_text: str,
    company_profile: str,
    executive_briefing: str,
    competitive_analysis: str,
    innovation_assessment: str,
    rfp_breakdown: str,
    eligibility_analysis: str,
):
    return gemini_client.generate_project_proposal(
        rfp_text,
        company_profile,
        executive_briefing,
        competitive_analysis,
        innovation_assessment,
        rfp_breakdown,
        eligibility_analysis,
    )