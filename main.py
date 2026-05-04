# main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os
from contextlib import asynccontextmanager

# Load environment variables first
load_dotenv()

# Routers from the 'app' sub-directory
from app import auth, admin, clinic_auth, patient_actions, clinic_actions, chat

# Routers from the root directory
from user_profile import router as profile_router
from vault import router as vault_router
from settings import router as settings_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🚀 MediVault Backend Started Successfully")
    yield
    print("👋 MediVault Backend Shutting Down")

app = FastAPI(lifespan=lifespan)

# CORS Middleware
origins = [
    "http://localhost:3000",
    os.getenv("FRONTEND_URL", ""),
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o for o in origins if o], # Filter out empty strings
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods (GET, POST, PUT, DELETE, etc.)
    allow_headers=["*"],  # Allows all headers (IMPORTANT: This includes 'Authorization')
)

# Register all API Routers
app.include_router(auth.router)
app.include_router(clinic_auth.router)
app.include_router(admin.router, prefix="/api/admin", tags=["Admin"])
app.include_router(patient_actions.router)
app.include_router(clinic_actions.router, prefix="/api/clinic_actions")
app.include_router(chat.router, prefix="/api/chat")
app.include_router(profile_router)
app.include_router(vault_router)
app.include_router(settings_router)

@app.get("/")
def read_root():
    return {"message": "MediVault Backend Working Successfully"}

# To run the server directly with `python main.py`
if __name__ == '__main__':
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)