from fastapi import APIRouter, Depends, Request, Form, UploadFile, File
from sqlalchemy.orm import Session
from services.rfp_AI_service import RFPAIService
from db.database import get_db

router = APIRouter()

@router.post("/rfp_AI")
async def create_rfp(request: Request, db: Session = Depends(get_db), project_name: str = Form(...), sample_rfp: UploadFile = File(...), company_profile: UploadFile = File(None)):
    return await RFPAIService.create_rfp(request, db, project_name, sample_rfp, company_profile)
