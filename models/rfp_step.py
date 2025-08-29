from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from models.base import Base

class RFPStep(Base):
    __tablename__ = "rfp_steps"
    id = Column(Integer, primary_key=True)
    rfp_id = Column(Integer, ForeignKey("rfps.id", ondelete="CASCADE"))
    step_master_id = Column(Integer, ForeignKey("rfp_step_master.id"))
    file_url = Column(String)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    created_by = Column(String)
    updated_by = Column(String)

    rfp = relationship("RFP", back_populates="steps")
    master = relationship("RFPStepMaster",  back_populates="steps")