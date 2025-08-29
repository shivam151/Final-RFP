from sqlalchemy.orm import Session
from models.project import Project

class ProjectRepository:
    @staticmethod
    def create_project(db: Session, data: dict) -> Project:
        project = Project(**data)
        db.add(project)
        db.commit()
        db.refresh(project)
        return project

    @staticmethod
    def get_project_by_id(db: Session, project_id: int) -> Project:
        return db.query(Project).filter(Project.id == project_id).first()

    @staticmethod
    def get_all_projects(db: Session, user_id: str) -> list[Project]:
        return db.query(Project).filter(Project.user_id == user_id).all()

    @staticmethod
    def delete_project(db: Session, project_id: int) -> bool:
        project = db.query(Project).filter(Project.id == project_id).first()
        if not project:
            return False
        db.delete(project)
        db.commit()
        return True
  