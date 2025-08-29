from sqlalchemy.orm import Session
from models.rfp_step import RFPStep
from sqlalchemy.orm import joinedload
from schemas.rfp_step import RFPStepOut
class RFPStepRepository:
    @staticmethod
    def create_rfp_step(db: Session, data: dict) -> RFPStep:
        rfp_step = RFPStep(**data)
        db.add(rfp_step)
        db.commit()
        db.refresh(rfp_step)
        return rfp_step
    
    @staticmethod
    def get_rfp_step_by_rfp_id_and_step_master_id(db: Session, rfp_id: int, step_master_id: int) -> RFPStep:
        return db.query(RFPStep).filter(
            RFPStep.rfp_id == rfp_id,
            RFPStep.step_master_id == step_master_id
        ).first()
    
    @staticmethod
    def get_rfp_steps_details_by_rfp_id(db: Session, rfp_id: int) -> list[RFPStepOut]:
        return db.query(RFPStep
                        ).options(joinedload(RFPStep.master)
                        ).filter(RFPStep.rfp_id == rfp_id
                        ).all()
    
        