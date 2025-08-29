from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import  relationship
from models.base import Base

class RFPStepMaster(Base):
    __tablename__ = "rfp_step_master"
    id = Column(Integer, primary_key=True)
    step_name = Column(String, nullable=False)
    step_order = Column(Integer, nullable=False)
    description = Column(String)

    steps = relationship("RFPStep", back_populates="master")