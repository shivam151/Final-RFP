from fastapi import APIRouter, UploadFile, Request, File, Form, Body
from services.rfp_service_old import (
    extract_docx_text,
    extract_pdf_text,
    rfp_breakdown,
    eligibility_analysis,
    extract_requirements,
    generate_tasks,
    analyze_competitive,
    innovation_assessment,
    executive_briefing,
    generate_proposal,
    extract_text
)

router = APIRouter()

@router.post("/extract-text")
async def extract_text_route(file: UploadFile = File(...)):
    return await extract_text(file)

@router.post("/rfp-breakdown")
async def rfp_breakdown_route(rfp_text: str = Form(...)):
    return rfp_breakdown(rfp_text)

@router.post("/eligibility-analysis")
async def eligibility_analysis_route(rfp_text: str = Form(...), company_profile: str = Form(...)):
    return eligibility_analysis(rfp_text, company_profile)

@router.post("/extract-requirements")
async def extract_requirements_route(rfp_text: str = Form(...)):
    return extract_requirements(rfp_text)

@router.post("/generate-tasks")
async def generate_tasks_route(extract_requirements_text: str = Form(...)):
    return generate_tasks(extract_requirements_text)

@router.post("/analyze-competitive")
async def analyze_competitive_route(rfp_text: str = Form(...), company_profile: str = Form(...)):
    return analyze_competitive(rfp_text, company_profile)

@router.post("/innovation-assessment")
async def innovation_assessment_route(rfp_text: str = Form(...)):
    return innovation_assessment(rfp_text)

@router.post("/executive-briefing")
async def executive_briefing_route(rfp_text: str = Form(...), company_profile: str = Form(...)):
    return executive_briefing(rfp_text, company_profile)

@router.post("/generate-proposal")
async def generate_proposal_route(
    rfp_text: str = Form(...),
    company_profile: str = Form(...),
    executive_briefing: str = Form(...),
    competitive_analysis: str = Form(...),
    innovation_assessment: str = Form(...),
    rfp_breakdown: str = Form(...),
    eligibility_analysis: str = Form(...)
):
    return generate_proposal(
        rfp_text,
        company_profile,
        executive_briefing,
        competitive_analysis,
        innovation_assessment,
        rfp_breakdown,
        eligibility_analysis,
    )