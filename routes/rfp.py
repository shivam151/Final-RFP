from fastapi import APIRouter, Depends, Request, Form, UploadFile, File
from sqlalchemy.orm import Session
from services.rfp_service import RFPService
from db.database import get_db

router = APIRouter()

@router.post("/rfp")
async def create_rfp(request: Request, db: Session = Depends(get_db), project_id: int = Form(...), sample_rfp: UploadFile = File(...), company_profile: UploadFile = File(None)):
    return await RFPService.create_rfp(request, db, project_id, sample_rfp, company_profile)

@router.get("/rfp/{project_id}")
def get_rfps_by_project_id(project_id: int, db: Session = Depends(get_db)):
    return RFPService.get_rfps_by_project_id(db, project_id)