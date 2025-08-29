from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from models.base import Base

class RFP(Base):
    __tablename__ = "rfps"
    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"))
    version = Column(Integer, nullable=False)
    user_id = Column(String, nullable=False)
    current_step_id = Column(Integer, ForeignKey("rfp_step_master.id"))  # Track current step by master table
    sample_rfp_url = Column(String)
    company_profile_url = Column(String)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    created_by = Column(String)
    updated_by = Column(String)

    project = relationship("Project", back_populates="rfps")
    current_step = relationship("RFPStepMaster")
    steps = relationship("RFPStep", back_populates="rfp", cascade="all, delete")