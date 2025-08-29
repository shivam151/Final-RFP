from fastapi import APIRouter, Depends, Request, Form, UploadFile, File
from sqlalchemy.orm import Session
from services.rfp_step_service import RFPStepService
from db.database import get_db
from schemas.rfp_step import RFPStepOut

router = APIRouter()

@router.post("/rfp_step")
async def create_rfp_step(request: Request, db: Session = Depends(get_db)):
    data = await request.json()
    return await RFPStepService.create_rfp_step(request, db, data)

@router.patch("/rfp_step")
async def update_rfp_step(request: Request, db: Session = Depends(get_db)):
    data = await request.json()
    return await RFPStepService.update_rfp_step(request, db, data)

@router.get("/rfp_step/{rfp_id}")
async def get_rfp_steps_details_by_rfp_id(request: Request, rfp_id: int, db: Session = Depends(get_db)):
    return await RFPStepService.get_rfp_steps_details_by_rfp_id(request, db, rfp_id)