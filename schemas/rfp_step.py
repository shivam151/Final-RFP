from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
 
class RFPStepMasterOut(BaseModel):
    id: int
    step_name: str
    step_order: int
    description: Optional[str]
 
    class Config:
        orm_mode = True
 
class RFPStepOut(BaseModel):
    id: int
    rfp_id: int
    step_master_id: int
    file_url: Optional[str]
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str]
    updated_by: Optional[str]
    master: RFPStepMasterOut  # Include child object
 
    class Config:
        orm_mode = True

class RFPOut(BaseModel):
    id: int
    project_id: int
    version: int
    user_id: str
    steps: List[RFPStepOut] = []  # important for including rfp_steps

    class Config:
        orm_mode = True