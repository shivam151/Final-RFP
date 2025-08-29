from fastapi import APIRouter, Depends, Request, Form, UploadFile, File
from sqlalchemy.orm import Session
from services.rfp_step_master_service import RFPStepMasterService
from db.database import get_db

router = APIRouter()

@router.get("/rfp_step_master")
def get_all_rfp_step_masters(db: Session = Depends(get_db)):
    return RFPStepMasterService.get_all(db)