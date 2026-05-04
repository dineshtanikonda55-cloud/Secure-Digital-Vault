# user_profile.py

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
import boto3
from botocore.client import Config
import os
import json
from pydantic import BaseModel

router = APIRouter()
SECRET_KEY = os.getenv("JWT_SECRET")
ALGORITHM = "HS256"
BUCKET_NAME = os.getenv("AWS_BUCKET_NAME")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

# Force AWS4-HMAC-SHA256
s3 = boto3.client("s3", config=Config(signature_version='s3v4'))

# === CHANGE 1: Get EMAIL from token, not username ===
def get_current_user_email(token: str = Depends(oauth2_scheme)):
    """
    Decodes the JWT token and returns the user's email from the 'sub' claim.
    """
    credentials_exception = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        # 'sub' claim (subject) is the standard place for the unique user ID, which we set as email
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
        return email
    except JWTError:
        raise credentials_exception

# Profile Model
class ProfileUpdate(BaseModel):
    phone: str
    dob: str
    gender: str

# Get Profile
@router.get("/profile")
# === CHANGE 2: Use the new dependency and variable name ===
def get_profile(email: str = Depends(get_current_user_email)):
    # === CHANGE 3: Use the correct S3 key structure ===
    key = f"users/{email}/profile.json"
    try:
        obj = s3.get_object(Bucket=BUCKET_NAME, Key=key)
        data = obj["Body"].read().decode("utf-8")
        user_data = json.loads(data)
        return {
            "phone": user_data.get("phone", ""),
            "dob": user_data.get("dob", ""),
            "gender": user_data.get("gender", ""),
        }
    except s3.exceptions.NoSuchKey:
        # This can happen if the profile file doesn't exist yet, which is valid
        return {"phone": "", "dob": "", "gender": ""}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Update Profile
@router.put("/profile")
# === CHANGE 4: Use the new dependency and variable name ===
def update_profile(update: ProfileUpdate, email: str = Depends(get_current_user_email)):
    # === CHANGE 5: Use the correct S3 key structure ===
    key = f"users/{email}/profile.json"
    try:
        # Read existing data to preserve other fields like password, username etc.
        try:
            obj = s3.get_object(Bucket=BUCKET_NAME, Key=key)
            existing = json.loads(obj["Body"].read().decode("utf-8"))
        except s3.exceptions.NoSuchKey:
            # If for some reason the profile doesn't exist, start with an empty dict
            existing = {}

        # Update only the fields from the request
        existing.update({
            "phone": update.phone,
            "dob": update.dob,
            "gender": update.gender,
        })

        s3.put_object(
            Bucket=BUCKET_NAME,
            Key=key,
            Body=json.dumps(existing),
            ContentType="application/json",
        )
        return {"msg": "Profile updated"}
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal Server Error")