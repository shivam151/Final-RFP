from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routes.project import router as project_router
from routes.rfp_old import router as rfp_router_old
from routes.rfp import router as rfp_router
from routes.rfp_step import router as rfp_step_router 
from routes.rfp_step_master import router as rfp_step_master_router
from routes.rfp_AI import router as rfp_AI_router
from middleware.auth_middleware import KeycloakAuthMiddleware
from db.database import Database 
from models.project import Project
from models.rfp import RFP
from models.rfp_step import RFPStep
from models.rfp_step_master import RFPStepMaster
from models.base import Base

db_instance = Database()
engine = db_instance.engine

# Create all tables if they do not exist
Base.metadata.create_all(bind=engine)

app = FastAPI()

origins = ["*"]

# # Add authentication middleware
app.add_middleware(KeycloakAuthMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

app.include_router(rfp_router_old, prefix="/rfp", tags=["RFP"])
app.include_router(rfp_router, prefix="/rfp", tags=["RFP"])
app.include_router(project_router, prefix="/rfp", tags=["RFP"])
app.include_router(rfp_step_router, prefix="/rfp", tags=["RFP"])
app.include_router(rfp_step_master_router, prefix="/rfp", tags=["RFP"])
app.include_router(rfp_AI_router, prefix="/rfp", tags=["RFP"])


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",  # Remove the app= parameter name
        host="0.0.0.0",
        port=4093,
    )
