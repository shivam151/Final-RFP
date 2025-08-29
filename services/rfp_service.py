from fastapi import Request, Form, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from db.rfp_repository import RFPRepository
from db.rfp_step_master_repository import RFPStepMasterRepository
from db.rfp_step_repository import RFPStepRepository
from utils.s3_utility import S3Utility
from services.rfp_service_old import (extract_text) 
import uuid
from utils.serialize_utility import SerializeUtility
class RFPService:
    @staticmethod
    async def create_rfp(request: Request, db: Session, project_id: int = Form(...), sample_rfp: UploadFile = File(...), company_profile: UploadFile = File(None)):
        username = request.state.user.get("preferred_username", "anonymous")
        user_id = request.state.user.get("sub")
        current_step_id = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 1)
        version = 1
        rfps = RFPRepository.get_rfp_by_project_id(db, project_id)
        if rfps:
            version = rfps[0].version + 1
        rfp_data = {
                "project_id": project_id,
                "created_by": username,
                "updated_by": username,
                "user_id": user_id,
                "current_step_id": current_step_id.id,
                "version": version
            }
        
        # Initialize S3Utility
        s3_utility = S3Utility()
        
        # Handle file uploads to S3
        uploaded_files = []
        sample_rfp_folder = "rfp_files/sample_rfp"
        company_profile_folder = "rfp_files/company_profile"
        try:
            if sample_rfp:
                file_extension = sample_rfp.filename.split(".")[-1] if sample_rfp.filename else "bin"
                unique_filename = f"sample_rfp_{user_id}_{uuid.uuid4()}.{file_extension}"
                file_content = await sample_rfp.read()
                sample_rfp_url = await s3_utility.upload_file(file_content, unique_filename, sample_rfp_folder)
                rfp_data["sample_rfp_url"] = sample_rfp_url
                uploaded_files.append((unique_filename, sample_rfp_folder))

            if company_profile:
                file_extension = company_profile.filename.split(".")[-1] if company_profile.filename else "bin"
                unique_filename = f"company_profile_{user_id}_{uuid.uuid4()}.{file_extension}"
                file_content = await company_profile.read()
                company_profile_url = await s3_utility.upload_file(file_content, unique_filename, company_profile_folder)
                rfp_data["company_profile_url"] = company_profile_url
                uploaded_files.append((unique_filename, company_profile_folder))
            
            # Create RFP in the database
            rfp =  RFPRepository.create_rfp(db, rfp_data)
            
            # RFP has been created successfully!! Now we can proceed with the first step of the RFP process.
            # Extract text from the sample RFP file
            step_file_folder = "rfp_files/extract_text"
            rfp_text = await extract_text(sample_rfp)
            file_content = rfp_text.get('text').encode('utf-8')
            unique_filename = f"extract_text_{user_id}_{uuid.uuid4()}.md"
            step_file_url = await s3_utility.upload_file(file_content, unique_filename, step_file_folder)
            uploaded_files.append((unique_filename, step_file_folder))

            rfp_step = {
                "rfp_id": rfp.id,
                "step_master_id": current_step_id.id,
                "created_by": username,
                "updated_by": username,
                "file_url": step_file_url
            }
            RFPStepRepository.create_rfp_step(db, rfp_step)
            data_dict = SerializeUtility._serialize(rfp)
            data ={
                "status": "success",
                "message": "RFP created successfully",
                "rfp": data_dict,
                "rfp_text": rfp_text.get('text'),
                "step_url": step_file_url
            }
            return data
            

            # If everything is successful, return the created RFP
            # Note: The RFPRepository.create_rfp method should return the created RFP object
            # return rfp

        except HTTPException as e:
            # Clean up uploaded files in case of HTTPException (e.g., S3 upload failure)
            print(f"Error creating RFP: {e}")
            for file_name, folder in uploaded_files:
                await s3_utility.delete_file(file_name, folder)
            return {
                "status_code": e.status_code,
                "message": e.detail
            }
        
    
    @staticmethod
    def get_rfps_by_project_id(db: Session, project_id: int):
        rfps = RFPRepository.get_rfp_by_project_id(db, project_id)
        if not rfps:
            return{
                "message": "No RFPs found for this project",
                "rfps": []
            }
            
        else:
            
            return {
                "status": "success",
                "message": "RFPs retrieved successfully",
                "rfps": rfps
            }