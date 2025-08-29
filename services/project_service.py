from fastapi import Request
from sqlalchemy.orm import Session
from db.project_repository import ProjectRepository

class ProjectService:
    @staticmethod
    async def create_project(request: Request, db: Session, data: dict):
        username = request.state.user.get("preferred_username", "anonymous")
        user_id = request.state.user.get("sub")
        data["created_by"] = username
        data["updated_by"] = username
        data["user_id"] = user_id
        result = ProjectRepository.create_project(db, data)
        return{
            "status_code": 201,
            "message": "Project created successfully",
            "data": result
        }
    
    
    async def getAll(request: Request, db: Session):
        user_id = request.state.user.get("sub")
        data = ProjectRepository.get_all_projects(db, user_id)
        return {
            "status_code": 200,
            "message": "Projects retrieved successfully",
            "data": data
        }    
    def delete_project(id: int, db: Session):
        data = ProjectRepository.delete_project(db, id)
        return {
            "status_code": 200 if data else 404,
            "message": "Project deleted successfully" if data else "Project not found",
            "data": None
        }