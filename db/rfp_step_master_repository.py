from sqlalchemy.orm import Session
from models.rfp_step_master import RFPStepMaster

class RFPStepMasterRepository:
    
    @staticmethod
    def get_rfp_step_master_by_step_order(db: Session, step_order: int) -> RFPStepMaster:
        return db.query(RFPStepMaster).filter(RFPStepMaster.step_order == step_order).first()

    @staticmethod
    def get_all(db: Session) -> list[RFPStepMaster]:
        return db.query(RFPStepMaster).all()    