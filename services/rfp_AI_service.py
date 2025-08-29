from fastapi import Request, Form, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from services.project_service import ProjectService
from services.rfp_service import RFPService
from services.rfp_step_service import RFPStepService
from utils.s3_utility import S3Utility
import uuid
class RFPAIService:
    @staticmethod
    async def create_rfp(request: Request, db: Session, project_name: str = Form(...), sample_rfp: UploadFile = File(...), company_profile: UploadFile = File(None)):
        try:
            s3_utility = S3Utility()

            data: dict = {
            "name": project_name
            }
            project = await ProjectService.create_project(request, db, data)
            project_id = project['data'].id

            rfp = await RFPService.create_rfp(request, db, project_id, sample_rfp, company_profile)

            company_profile_url= await s3_utility.generate_presigned_url(rfp.get('rfp').get('company_profile_url', None))
            
            sample_rfp_url= await s3_utility.generate_presigned_url(rfp.get('rfp').get('sample_rfp_url', None))
            
            step_url_1_extract_text= await s3_utility.generate_presigned_url(rfp.get('step_url', None))

            step_2_rfp_breakdown= await RFPStepService.create_rfp_step(request, db, {
                "rfp_id": rfp.get('rfp').get('id'),
                "step_order": 2,
            })
            step_url_2_rfp_breakdown= await s3_utility.generate_presigned_url(step_2_rfp_breakdown.get('data', {}).get('step_file_url', None))

            step_3_eligibility_analysis= await RFPStepService.create_rfp_step(request, db, {
                "rfp_id": rfp.get('rfp').get('id'),
                "step_order": 3,
            })
            step_url_3_eligibility_analysis= await s3_utility.generate_presigned_url(step_3_eligibility_analysis.get('data', {}).get('step_file_url', None))

            step_4_extract_requirements= await RFPStepService.create_rfp_step(request, db, {
                "rfp_id": rfp.get('rfp').get('id'),
                "step_order": 4,
            })
            step_url_4_extract_requirements= await s3_utility.generate_presigned_url(step_4_extract_requirements.get('data', {}).get('step_file_url', None))

            step_5_generate_tasks= await RFPStepService.create_rfp_step(request, db, {
                "rfp_id": rfp.get('rfp').get('id'),
                "step_order": 5,
            })
            step_url_5_generate_tasks= await s3_utility.generate_presigned_url(step_5_generate_tasks.get('data', {}).get('step_file_url', None))

            step_6_analyze_competitive= await RFPStepService.create_rfp_step(request, db, {
                "rfp_id": rfp.get('rfp').get('id'),
                "step_order": 6,
            })
            step_url_6_analyze_competitive= await s3_utility.generate_presigned_url(step_6_analyze_competitive.get('data', {}).get('step_file_url', None))

            step_7_innovation_assessment= await RFPStepService.create_rfp_step(request, db, {
                "rfp_id": rfp.get('rfp').get('id'),
                "step_order": 7,
            })
            step_url_7_innovation_assessment= await s3_utility.generate_presigned_url(step_7_innovation_assessment.get('data', {}).get('step_file_url', None))

            step_8_executive_briefing= await RFPStepService.create_rfp_step(request, db, {
                "rfp_id": rfp.get('rfp').get('id'),
                "step_order": 8,
            })
            step_url_8_executive_briefing= await s3_utility.generate_presigned_url(step_8_executive_briefing.get('data', {}).get('step_file_url', None))

            step_9_generate_proposal= await RFPStepService.create_rfp_step(request, db, {
                "rfp_id": rfp.get('rfp').get('id'),
                "step_order": 9,
            })
            step_url_9_generate_proposal= await s3_utility.generate_presigned_url(step_9_generate_proposal.get('data', {}).get('step_file_url', None))

            return {
                "project_name" : project_name,
                "company_profile_url": company_profile_url,
                "sample_rfp_url": sample_rfp_url,
                "step_url_1_extract_text": step_url_1_extract_text,
                "step_url_2_rfp_breakdown": step_url_2_rfp_breakdown,
                "step_url_3_eligibility_analysis": step_url_3_eligibility_analysis,
                "step_url_4_extract_requirements": step_url_4_extract_requirements,
                "step_url_5_generate_tasks": step_url_5_generate_tasks,
                "step_url_6_analyze_competitive": step_url_6_analyze_competitive,
                "step_url_7_innovation_assessment": step_url_7_innovation_assessment,
                "step_url_8_executive_briefing": step_url_8_executive_briefing,
                "step_url_9_generate_proposal": step_url_9_generate_proposal
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
        
    
   