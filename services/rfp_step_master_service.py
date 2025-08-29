from sqlalchemy.orm import Session
from db.rfp_step_master_repository import RFPStepMasterRepository

class RFPStepMasterService:
    
    @staticmethod
    def get_all(db: Session):
        rpf_steps_master_data = RFPStepMasterRepository.get_all(db)
        return {
            "status_code": 200,
            "message": "RFP Steps retrieved successfully",
            "data": rpf_steps_master_data
        }

        