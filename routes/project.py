from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from services.project_service import ProjectService
from db.database import get_db

router = APIRouter()

@router.post("/project")
async def create_project(request: Request, db: Session = Depends(get_db)):
    data = await request.json()
    return await ProjectService.create_project(request, db, data)

@router.get("/project")
async def get_projects(request: Request, db: Session = Depends(get_db)):
    return await ProjectService.getAll(request, db)

@router.delete("/project/{id}")
async def delete_project(id: int, db: Session = Depends(get_db)):
    return ProjectService.delete_project(id, db)