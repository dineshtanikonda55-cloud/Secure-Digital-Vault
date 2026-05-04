# vault.py (Final Version)
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
import os
from app.auth import verify_patient_token
from app.aws_utils import get_file_url
import boto3

BUCKET_NAME = os.getenv("AWS_BUCKET_NAME")
REGION = os.getenv("AWS_REGION")
s3 = boto3.client("s3", region_name=REGION)
router = APIRouter()

@router.post("/api/patient/vault/upload", tags=["Vault"])
async def upload_file_to_vault(file: UploadFile = File(...), user_data: dict = Depends(verify_patient_token)):
    email = user_data.get("email")
    if not email: raise HTTPException(status_code=403, detail="Could not validate user credentials")
    key = f"users/{email}/vault/{file.filename}"
    try:
        s3.upload_fileobj(file.file, BUCKET_NAME, key)
        return {"message": "File uploaded successfully", "file_key": key}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/patient/vault/files", tags=["Vault"])
def list_vault_files(user_data: dict = Depends(verify_patient_token)):
    email = user_data.get("email")
    if not email: raise HTTPException(status_code=403, detail="Could not validate user credentials")
    prefix = f"users/{email}/vault/"
    files = []
    try:
        response = s3.list_objects_v2(Bucket=BUCKET_NAME, Prefix=prefix)
        if "Contents" in response:
            for obj in response["Contents"]:
                if not obj["Key"].endswith("/"):
                    url = get_file_url(obj['Key'])
                    files.append({"key": obj['Key'], "name": os.path.basename(obj['Key']), "url": url})
        return files
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/api/patient/vault/delete/{filename}", tags=["Vault"])
def delete_vault_file(filename: str, user_data: dict = Depends(verify_patient_token)):
    email = user_data.get("email")
    if not email: raise HTTPException(status_code=403, detail="Could not validate user credentials")
    key = f"users/{email}/vault/{filename}"
    try:
        s3.delete_object(Bucket=BUCKET_NAME, Key=key)
        return {"message": "File deleted"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/api/patient/vault/download/{filename}", tags=["Vault"])
def download_vault_file(filename: str, user_data: dict = Depends(verify_patient_token)):
    email = user_data.get("email")
    if not email: raise HTTPException(status_code=403, detail="Could not validate user credentials")
    key = f"users/{email}/vault/{filename}"
    try:
        download_url = get_file_url(key)
        return {"url": download_url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not get download link: {e}")

@router.get("/api/patient/vault/share/{filename}", tags=["Vault"])
def share_vault_file(filename: str, user_data: dict = Depends(verify_patient_token)):
    email = user_data.get("email")
    if not email: raise HTTPException(status_code=403, detail="Could not validate user credentials")
    key = f"users/{email}/vault/{filename}"
    try:
        share_url = get_file_url(key)
        return {"url": share_url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not get share link: {e}")