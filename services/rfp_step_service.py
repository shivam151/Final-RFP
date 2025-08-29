from fastapi import Request, Form, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from db.rfp_repository import RFPRepository
from db.rfp_step_master_repository import RFPStepMasterRepository
from db.rfp_step_repository import RFPStepRepository
from utils.s3_utility import S3Utility
from services.rfp_service_old import (extract_text) 
from services.gemini_client import GeminiClient
from utils.serialize_utility import SerializeUtility
from schemas.rfp_step import RFPStepOut
gemini_client = GeminiClient()

import uuid


class RFPStepService:
 
    @staticmethod
    async def get_rfp_steps_details_by_rfp_id(request: Request, db: Session, rfp_id: int):
        rfp_steps = RFPStepRepository.get_rfp_steps_details_by_rfp_id(db, rfp_id)
        if not rfp_steps:
            return {
                "status_code": 404,
                "message": "RFP steps not found",
                "data": None
            }
        
        # Initialize S3Utility to fetch file content
        s3_utility = S3Utility()
        updated_steps = []
        for step in rfp_steps:
            if step.file_url:
                try:
                    file_bytes = await s3_utility.get_data_from_s3_by_url(step.file_url)
                    # If you want plain text
                    try:
                        file_content = file_bytes.decode('utf-8')
                        file_content = file_bytes
                    except UnicodeDecodeError:
                        # Binary file fallback
                        file_content = file_bytes
                        
                    # Attach to object (could replace file_url or add a new property)
                    step.file_content = file_content
                    step.file_url = None  # Optional: Remove raw URL
                except Exception as e:
                    step.file_content = None
                    # You could also handle/log the error here
            updated_steps.append(step)

        return {
            "status_code": 200,
            "message": "RFP steps fetched successfully",
            "data": updated_steps
        }
    @staticmethod
    async def create_rfp_step(request: Request, db: Session, data: dict):
        username = request.state.user.get("preferred_username", "anonymous")
        user_id = request.state.user.get("sub")
        rfp_id = data.get("rfp_id")
        step_order = data.get("step_order")
        rfp_text_from_state = data.get("rfp_text")
        extract_requirement_text_from_state = data.get("extract_requirement_text")
        rfp = RFPRepository.get_rfp_by_id(db, rfp_id)
        print(f"fetching rfp object: {rfp}")
        # vaidate if step order is not one more then the current step order
        # if rfp.current_step.step_order + 1 != step_order:
        if rfp.current_step.step_order + 1 != step_order:
            return {
                "status_code": 400,
                "message": "Invalid step order",
                "data": None
            } 
        if not rfp:
            return {
                "status_code": 404,
                "message": "RFP not found",
                "data": None
            }
       
        # Initialize S3Utility
        s3_utility = S3Utility()

        # get current step master id
        current_step_id = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, step_order)

        # get rfp step by rfp id and step master id
        rfp_step = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, current_step_id.id)
        if rfp_step:
            return {
                "status_code": 400,
                "message": "RFP Step already exists for this step order",
                "data": None
            }
        match step_order:
            # analyze-rfp
            case 2:
                print("Step 2: Analyze RFP")
                # get rfp step master by step order
                if not rfp_text_from_state:
                    rfp_step_master_1 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 1)
 
                    rfp_step_1 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_step_master_1.id)
               
                    # read file of step 1 (extract text) from s3
                    rfp_step_1_data = await s3_utility.get_data_from_s3_by_url(rfp_step_1.file_url)
                else:
                    rfp_step_1_data = rfp_text_from_state.encode('utf-8')
                #llm call
                llm_output = gemini_client.analyze_rfp(rfp_step_1_data).get('result')
               
                #put llm output to s3
                file_content = llm_output.encode('utf-8')
                unique_filename = f"rfp_breakdown_{user_id}_{uuid.uuid4()}.md"
                step_file_url = await s3_utility.upload_file(file_content, unique_filename, 'rfp_files/rfp_breakdown')
 
                rfp_step = {
                    "rfp_id": rfp_id,
                    "step_master_id": current_step_id.id,
                    "file_url": step_file_url,
                    "created_by": username,
                    "updated_by": username,
                }
                RFPStepRepository.create_rfp_step(db, rfp_step)
                RFPRepository.update_rfp_current_step_id(db, rfp_id, current_step_id.id)
                return {
                    "status_code": 200,
                    "message": "RFP Step created successfully",
                    "data": {
                        "llm_output": llm_output,
                        "step_file_url": step_file_url
                    }
                }
            
            # analyze-eligibility
            case 3:
                print("Step 3: Analyze Eligibility")
                rfp = RFPRepository.get_rfp_by_id(db, rfp_id)
                company_profile_data = await s3_utility.get_data_from_s3_by_url(rfp.company_profile_url)
                if not rfp_text_from_state:
                    rfp_master_step_1 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 1)
                    rfp_step_1 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_1.id)
                    rfp_text = await s3_utility.get_data_from_s3_by_url(rfp_step_1.file_url)
                else:   
                    rfp_text = rfp_text_from_state.encode('utf-8')
                llm_output = gemini_client.analyze_eligibility(rfp_text, company_profile_data).get('result')
                file_content = llm_output.encode('utf-8')
                unique_filename = f"eligibility_analysis_{user_id}_{uuid.uuid4()}.md"
                step_file_url = await s3_utility.upload_file(file_content, unique_filename, 'rfp_files/eligibility_analysis')
                rfp_step = {
                    "rfp_id": rfp_id,
                    "step_master_id": current_step_id.id,
                    "file_url": step_file_url,
                    "created_by": username,
                    "updated_by": username,
                }
                RFPStepRepository.create_rfp_step(db, rfp_step)
                RFPRepository.update_rfp_current_step_id(db, rfp_id, current_step_id.id)
                return {
                    "status_code": 200,
                    "message": "RFP Step created successfully",
                    "data": {
                        "llm_output": llm_output,
                        "step_file_url": step_file_url
                    }
                }
            
            # extract-requirements
            case 4:
                print("Step 4: Extract Requirements")
                if not rfp_text_from_state:
                    rfp_master_step_1 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 1)
                    rfp_step_1 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_1.id)
                    rfp_text = await s3_utility.get_data_from_s3_by_url(rfp_step_1.file_url)
                else:
                    rfp_text = rfp_text_from_state.encode('utf-8')
                llm_output = gemini_client.extract_requirements(rfp_text).get('result')
                file_content = llm_output.encode('utf-8')
                unique_filename = f"extract_requirements_{user_id}_{uuid.uuid4()}.md"
                step_file_url = await s3_utility.upload_file(file_content, unique_filename, 'rfp_files/extract_requirements')
                
                rfp_step = {
                    "rfp_id": rfp_id,
                    "step_master_id": current_step_id.id,
                    "file_url": step_file_url,
                    "created_by": username,
                    "updated_by": username,
                }

                RFPStepRepository.create_rfp_step(db, rfp_step)
                RFPRepository.update_rfp_current_step_id(db, rfp_id, current_step_id.id)
                return {
                    "status_code": 200,
                    "message": "RFP Step created successfully",
                    "data": {
                        "extract-requirements": llm_output,
                        "step_file_url": step_file_url
                    }
                }

            # generate-tasks
            case 5:
                print("Step 5: Generate Tasks")
                if not extract_requirement_text_from_state:
                    rfp_master_step_4 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 4)
                    rfp_step_4 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_4.id)
                    extract_requirement_text = await s3_utility.get_data_from_s3_by_url(rfp_step_4.file_url)
                else:
                    extract_requirement_text = extract_requirement_text_from_state.encode('utf-8')
                llm_output = gemini_client.generate_tasks(extract_requirement_text).get('result')
                file_content = llm_output.encode('utf-8')
                unique_filename = f"generate_tasks_{user_id}_{uuid.uuid4()}.md"
                step_file_url = await s3_utility.upload_file(file_content, unique_filename, 'rfp_files/generate_tasks')
                
                rfp_step = {
                    "rfp_id": rfp_id,
                    "step_master_id": current_step_id.id,
                    "file_url": step_file_url,
                    "created_by": username,
                    "updated_by": username,
                }
                RFPStepRepository.create_rfp_step(db, rfp_step)
                RFPRepository.update_rfp_current_step_id(db, rfp_id, current_step_id.id)
                
                return {
                    "status_code": 200,
                    "message": "RFP Step created successfully",
                    "data": {
                        "llm_output": llm_output,
                        "step_file_url": step_file_url
                    }
                }
            
            # analyze-competitive
            case 6:
                print("Step 6: Analyze Competitive Landscape")
                rfp = RFPRepository.get_rfp_by_id(db, rfp_id)
                company_profile_data = s3_utility.get_data_from_s3_by_url(rfp.company_profile_url)
                if not rfp_text_from_state:
                    rfp_master_step_1 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 1)
                    rfp_step_1 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_1.id)
                    rfp_text = await s3_utility.get_data_from_s3_by_url(rfp_step_1.file_url)
                else:
                    rfp_text = rfp_text_from_state.encode('utf-8')
                llm_output = gemini_client.analyze_competitive_landscape(rfp_text, company_profile_data).get('result')
                file_content = llm_output.encode('utf-8')
                unique_filename = f"analyze_competitive_{user_id}_{uuid.uuid4()}.md"
                step_file_url = await s3_utility.upload_file(file_content, unique_filename, 'rfp_files/analyze_competitive')
                
                rfp_step = {
                    "rfp_id": rfp_id,
                    "step_master_id": current_step_id.id,
                    "file_url": step_file_url,
                    "created_by": username,
                    "updated_by": username,
                }
                RFPStepRepository.create_rfp_step(db, rfp_step)
                RFPRepository.update_rfp_current_step_id(db, rfp_id, current_step_id.id)
                
                return {
                    "status_code": 200,
                    "message": "RFP Step created successfully",
                    "data": {
                        "llm_output": llm_output,
                        "step_file_url": step_file_url
                    }
                }
            
            # innovation-assessment
            case 7:
                print("Step 7: Innovation Assessment")
                if not rfp_text_from_state:
                    rfp_master_step_1 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 1)
                    rfp_step_1 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_1.id)
                    rfp_text = await s3_utility.get_data_from_s3_by_url(rfp_step_1.file_url)
                else:
                    rfp_text = rfp_text_from_state.encode('utf-8')
                llm_output = gemini_client.assess_innovation_opportunities(rfp_text).get('result')
                file_content = llm_output.encode('utf-8')
                unique_filename = f"innovation_assessment_{user_id}_{uuid.uuid4()}.md"
                step_file_url = await s3_utility.upload_file(file_content, unique_filename, 'rfp_files/innovation_assessment') 

                rfp_step = {
                    "rfp_id": rfp_id,
                    "step_master_id": current_step_id.id,
                    "file_url": step_file_url,
                    "created_by": username,
                    "updated_by": username,
                }
                RFPStepRepository.create_rfp_step(db, rfp_step)
                RFPRepository.update_rfp_current_step_id(db, rfp_id, current_step_id.id)
                
                return {
                    "status_code": 200,
                    "message": "RFP Step created successfully",
                    "data": {
                        "llm_output": llm_output,
                        "step_file_url": step_file_url
                    }
                }
            
            # executive-briefing
            case 8:
                print("Step 8: Executive Briefing")
                rfp = RFPRepository.get_rfp_by_id(db, rfp_id)
                company_profile_data = s3_utility.get_data_from_s3_by_url(rfp.company_profile_url)
                if not rfp_text_from_state:
                    rfp_master_step_1 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 1)
                    rfp_step_1 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_1.id)
                    rfp_text = await s3_utility.get_data_from_s3_by_url(rfp_step_1.file_url)
                else:
                    rfp_text = rfp_text_from_state.encode('utf-8')
                llm_output = gemini_client.generate_executive_briefing(rfp_text, company_profile_data).get('result')
                file_content = llm_output.encode('utf-8')
                unique_filename = f"executive_briefing_{user_id}_{uuid.uuid4()}.md"
                step_file_url = await s3_utility.upload_file(file_content, unique_filename, 'rfp_files/executive_briefing')

                rfp_step = {
                    "rfp_id": rfp_id,
                    "step_master_id": current_step_id.id,
                    "file_url": step_file_url,
                    "created_by": username,
                    "updated_by": username,
                }
                RFPStepRepository.create_rfp_step(db, rfp_step)
                RFPRepository.update_rfp_current_step_id(db, rfp_id, current_step_id.id)
                
                return {
                    "status_code": 200,
                    "message": "RFP Step created successfully",
                    "data": {
                        "llm_output": llm_output,
                        "step_file_url": step_file_url
                    }
                }
            
            # generate-proposal
            case 9:
                print("Step 9: Generate Proposal")
                rfp = RFPRepository.get_rfp_by_id(db, rfp_id)
                company_profile_data = s3_utility.get_data_from_s3_by_url(rfp.company_profile_url)
                if not rfp_text_from_state:
                    rfp_master_step_1 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 1)
                    rfp_step_1 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_1.id)
                    rfp_text = await s3_utility.get_data_from_s3_by_url(rfp_step_1.file_url)    
                else:
                    rfp_text = rfp_text_from_state.encode('utf-8')

                rfp_master_step_2 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 2)
                rfp_step_2 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_2.id)
                rfp_breakdown = await s3_utility.get_data_from_s3_by_url(rfp_step_2.file_url)

                rfp_master_step_3 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 3)
                rfp_step_3 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_3.id)
                eligibility_analysis = await s3_utility.get_data_from_s3_by_url(rfp_step_3.file_url)

                rfp_master_step_6 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 6)
                rfp_step_6 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_6.id)
                competitive_analysis = await s3_utility.get_data_from_s3_by_url(rfp_step_6.file_url)

                rfp_master_step_7 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 7)
                rfp_step_7 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_7.id)
                innovation_assessment = await s3_utility.get_data_from_s3_by_url(rfp_step_7.file_url)

                rfp_master_step_8 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 8)
                rfp_step_8 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_8.id)
                executive_briefing = await s3_utility.get_data_from_s3_by_url(rfp_step_8.file_url)

                llm_output = gemini_client.generate_project_proposal(
                    rfp_text,
                    company_profile_data,
                    executive_briefing,
                    competitive_analysis,
                    innovation_assessment,
                    rfp_breakdown,
                    eligibility_analysis
                ).get('result')
                file_content = llm_output.encode('utf-8')
                unique_filename = f"generate_proposal_{user_id}_{uuid.uuid4()}.md"
                step_file_url = await s3_utility.upload_file(file_content, unique_filename, 'rfp_files/generate_proposal')

                rfp_step = {
                    "rfp_id": rfp_id,
                    "step_master_id": current_step_id.id,
                    "file_url": step_file_url,
                    "created_by": username,
                    "updated_by": username,
                }
                RFPStepRepository.create_rfp_step(db, rfp_step)
                RFPRepository.update_rfp_current_step_id(db, rfp_id, current_step_id.id)

                return {
                    "status_code": 200,
                    "message": "RFP Step created successfully",
                    "data": {
                        "llm_output": llm_output,
                        "step_file_url": step_file_url
                    }
                }

            case _:
                return {
                    "status_code": 400,
                    "message": "Invalid step order",
                    "data": None
                }
        
        return {
            "status_code": 400,
            "message": "Invalid step order",
            "data": None
        }
        
    @staticmethod
    async def update_rfp_step(request: Request, db: Session, data: dict):
        username = request.state.user.get("preferred_username", "anonymous")
        user_id = request.state.user.get("sub")
        rfp_id = data.get("rfp_id")
        step_order = data.get("step_order")
        rfp = RFPRepository.get_rfp_by_id(db, rfp_id)
       
        # Initialize S3Utility
        s3_utility = S3Utility()

        # get current step master id
        current_step_id = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, step_order)

        # get rfp step by rfp id and step master id
        rfp_step = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, current_step_id.id)
        if not rfp_step:
            return {
                "status_code": 404,
                "message": "RFP Step not found for this step order",
                "data": None
            }
        match step_order:
            # analyze-rfp
            case 2:
                print("Step 2: Analyze RFP")
                rfp_step_master_1 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 1) 
                rfp_step_1 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_step_master_1.id)
                rfp_text = await s3_utility.get_data_from_s3_by_url(rfp_step_1.file_url)
               
                #llm call
                llm_output = gemini_client.analyze_rfp(rfp_text).get('result')
                file_content = llm_output.encode('utf-8')
                step_file_url = await s3_utility.upload_file_by_url(file_content, rfp_step.file_url)
                
                return {
                    "status_code": 200,
                    "message": "RFP Step updated successfully",
                    "data": {
                        "llm_output": llm_output,
                    }
                }
            
            # analyze-eligibility
            case 3:
                print("Step 3: Analyze Eligibility")
                rfp = RFPRepository.get_rfp_by_id(db, rfp_id)
                company_profile_data = await s3_utility.get_data_from_s3_by_url(rfp.company_profile_url)
 
                rfp_master_step_1 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 1)
                rfp_step_1 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_1.id)
                rfp_text = await s3_utility.get_data_from_s3_by_url(rfp_step_1.file_url)
 
                llm_output = gemini_client.analyze_eligibility(rfp_text, company_profile_data).get('result')
                file_content = llm_output.encode('utf-8')
                step_file_url = await s3_utility.upload_file_by_url(file_content, rfp_step.file_url)
                
                return {
                    "status_code": 200,
                    "message": "RFP Step updated successfully",
                    "data": {
                        "llm_output": llm_output,
                    }
                }
            
            # extract-requirements
            case 4:
                print("Step 4: Extract Requirements")
                rfp_master_step_1 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 1)
                rfp_step_1 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_1.id)
                rfp_text = await s3_utility.get_data_from_s3_by_url(rfp_step_1.file_url)

                llm_output = gemini_client.extract_requirements(rfp_text).get('result')
                file_content = llm_output.encode('utf-8')
                unique_filename = f"extract_requirements_{user_id}_{uuid.uuid4()}.md"
                step_file_url = await s3_utility.upload_file_by_url(file_content, rfp_step.file_url)
                
                return {
                    "status_code": 200,
                    "message": "RFP Step updated successfully",
                    "data": {
                        "llm_output": llm_output,
                    }
                }

            # generate-tasks
            case 5:
                print("Step 5: Generate Tasks")
                rfp_master_step_4 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 4)
                rfp_step_4 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_4.id)
                extract_requirement_text = await s3_utility.get_data_from_s3_by_url(rfp_step_4.file_url)

                llm_output = gemini_client.generate_tasks(extract_requirement_text).get('result')
                file_content = llm_output.encode('utf-8')
                unique_filename = f"generate_tasks_{user_id}_{uuid.uuid4()}.md"
                step_file_url = await s3_utility.upload_file_by_url(file_content, rfp_step.file_url)
                
                return {
                    "status_code": 200,
                    "message": "RFP Step updated successfully",
                    "data": {
                        "llm_output": llm_output,
                    }
                }
            
            # analyze-competitive
            case 6:
                print("Step 6: Analyze Competitive Landscape")
                rfp = RFPRepository.get_rfp_by_id(db, rfp_id)
                company_profile_data = s3_utility.get_data_from_s3_by_url(rfp.company_profile_url)

                rfp_master_step_1 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 1)
                rfp_step_1 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_1.id)
                rfp_text = await s3_utility.get_data_from_s3_by_url(rfp_step_1.file_url)

                llm_output = gemini_client.analyze_competitive_landscape(rfp_text, company_profile_data).get('result')
                file_content = llm_output.encode('utf-8')
                unique_filename = f"analyze_competitive_{user_id}_{uuid.uuid4()}.md"
                step_file_url = await s3_utility.upload_file_by_url(file_content, rfp_step.file_url)
                
                return {
                    "status_code": 200,
                    "message": "RFP Step updated successfully",
                    "data": {
                        "llm_output": llm_output,
                    }
                }
            
            # innovation-assessment
            case 7:
                print("Step 7: Innovation Assessment")
                rfp_master_step_1 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 1)
                rfp_step_1 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_1.id)
                rfp_text = await s3_utility.get_data_from_s3_by_url(rfp_step_1.file_url)

                llm_output = gemini_client.assess_innovation_opportunities(rfp_text).get('result')
                file_content = llm_output.encode('utf-8')
                unique_filename = f"innovation_assessment_{user_id}_{uuid.uuid4()}.md"
                step_file_url = await s3_utility.upload_file_by_url(file_content, rfp_step.file_url) 

                return {
                    "status_code": 200,
                    "message": "RFP Step updated successfully",
                    "data": {
                        "llm_output": llm_output,
                    }
                }
            
            # executive-briefing
            case 8:
                print("Step 8: Executive Briefing")
                rfp = RFPRepository.get_rfp_by_id(db, rfp_id)
                company_profile_data = s3_utility.get_data_from_s3_by_url(rfp.company_profile_url)

                rfp_master_step_1 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 1)
                rfp_step_1 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_1.id)
                rfp_text = await s3_utility.get_data_from_s3_by_url(rfp_step_1.file_url)

                llm_output = gemini_client.generate_executive_briefing(rfp_text, company_profile_data).get('result')
                file_content = llm_output.encode('utf-8')
                unique_filename = f"executive_briefing_{user_id}_{uuid.uuid4()}.md"
                step_file_url = await s3_utility.upload_file_by_url(file_content, rfp_step)

                return {
                    "status_code": 200,
                    "message": "RFP Step updated successfully",
                    "data": {
                        "llm_output": llm_output,
                    }
                }
            
            # generate-proposal
            case 9:
                print("Step 9: Generate Proposal")
                rfp = RFPRepository.get_rfp_by_id(db, rfp_id)
                company_profile_data = s3_utility.get_data_from_s3_by_url(rfp.company_profile_url)

                rfp_master_step_1 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 1)
                rfp_step_1 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_1.id)
                rfp_text = await s3_utility.get_data_from_s3_by_url(rfp_step_1.file_url)

                rfp_master_step_2 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 2)
                rfp_step_2 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_2.id)
                rfp_breakdown = await s3_utility.get_data_from_s3_by_url(rfp_step_2.file_url)

                rfp_master_step_3 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 3)
                rfp_step_3 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_3.id)
                eligibility_analysis = await s3_utility.get_data_from_s3_by_url(rfp_step_3.file_url)

                rfp_master_step_6 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 6)
                rfp_step_6 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_6.id)
                competitive_analysis = await s3_utility.get_data_from_s3_by_url(rfp_step_6.file_url)

                rfp_master_step_7 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 7)
                rfp_step_7 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_7.id)
                innovation_assessment = await s3_utility.get_data_from_s3_by_url(rfp_step_7.file_url)

                rfp_master_step_8 = RFPStepMasterRepository.get_rfp_step_master_by_step_order(db, 8)
                rfp_step_8 = RFPStepRepository.get_rfp_step_by_rfp_id_and_step_master_id(db, rfp_id, rfp_master_step_8.id)
                executive_briefing = await s3_utility.get_data_from_s3_by_url(rfp_step_8.file_url)

                llm_output = gemini_client.generate_project_proposal(
                    rfp_text,
                    company_profile_data,
                    executive_briefing,
                    competitive_analysis,
                    innovation_assessment,
                    rfp_breakdown,
                    eligibility_analysis
                ).get('result')
                file_content = llm_output.encode('utf-8')
                unique_filename = f"generate_proposal_{user_id}_{uuid.uuid4()}.md"
                step_file_url = await s3_utility.upload_file_by_url(file_content, rfp_step.file_url)

                return {
                    "status_code": 200,
                    "message": "RFP Step updated successfully",
                    "data": {
                        "llm_output": llm_output,
                    }
                }

            case _:
                return {
                    "status_code": 400,
                    "message": "Invalid step order",
                    "data": None
                }
        
        return {
            "status_code": 400,
            "message": "Invalid step order",
            "data": None
        }
        
    
    