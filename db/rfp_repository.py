from sqlalchemy.orm import Session
from models.rfp import RFP
from models.rfp_step import RFPStep
from schemas.rfp_step import RFPOut
from sqlalchemy.orm import joinedload

class RFPRepository:
    @staticmethod
    def create_rfp(db: Session, data: dict) -> RFP:
        rfp = RFP(**data)
        db.add(rfp)
        db.commit()
        db.refresh(rfp)
        return rfp

    @staticmethod
    def get_rfp_by_id(db: Session, rfp_id: int) -> RFPOut:
        return db.query(RFP).options(joinedload(RFP.steps)).filter(RFP.id == rfp_id).first()
    
    @staticmethod
    def get_rfp_by_project_id(db: Session, project_id: int) -> list[RFPOut]:
        return db.query(RFP).options(joinedload(RFP.steps).joinedload(RFPStep.master)).filter(RFP.project_id == project_id).order_by(RFP.version.desc()).all()

    @staticmethod
    def get_all_rfps(db: Session, user_id: str) -> list[RFP]:
        return db.query(RFP).filter(RFP.user_id == user_id).all()
    
    @staticmethod
    def update_rfp_current_step_id(db: Session, rfp_id: int, current_step_id: int):
        rfp = db.query(RFP).filter(RFP.id == rfp_id).first()
        if rfp:
            rfp.current_step_id = current_step_id
            db.commit()
            db.refresh(rfp)
            return rfp
        return None
    