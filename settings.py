from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from typing import Optional
import boto3
from passlib.context import CryptContext
import os

router = APIRouter(prefix="/settings", tags=["Settings"])

SECRET_KEY = os.getenv("JWT_SECRET")
ALGORITHM = "HS256"

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

s3 = boto3.client('s3')
bucket_name = "medivault-bucket"

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")


# Pydantic Models
class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str


def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        return email
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")


@router.put("/change-password")
def change_password(data: PasswordChangeRequest, email: str = Depends(get_current_user)):
    # Get user from S3
    response = s3.get_object(Bucket=bucket_name, Key=f"users/{email}/profile.json")
    user_data = response['Body'].read().decode('utf-8')

    import json
    user = json.loads(user_data)

    if not pwd_context.verify(data.current_password, user["password"]):
        raise HTTPException(status_code=400, detail="Incorrect current password")

    user["password"] = pwd_context.hash(data.new_password)

    # Save updated user data
    s3.put_object(Bucket=bucket_name, Key=f"users/{email}/profile.json", Body=json.dumps(user))
    return {"message": "Password changed successfully"}


@router.delete("/delete-account")
def delete_account(email: str = Depends(get_current_user)):
    try:
        s3.delete_object(Bucket=bucket_name, Key=f"users/{email}/profile.json")
        return {"message": "Account deleted"}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Account deletion failed")
