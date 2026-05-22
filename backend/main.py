from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from pymongo import MongoClient
from datetime import datetime
from typing import List, Optional

app = FastAPI(title="AquaSense Core API", version="1.0.0")

# ==============================================================================
# 1. CORS CONFIGURATION (Allows Web & Mobile Frontends to Connect)
# ==============================================================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Allows connections from any IP (great for local network testing)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==============================================================================
# 2. MONGODB ATLAS CONNECTION
# ==============================================================================
# TODO: Update this string with your real MongoDB Atlas connection parameters later!
MONGO_URI = "mongodb+srv://aquasense_admin:123123123@aquasense.yjnnaj9.mongodb.net/?appName=aquasense"

try:
    mongo_client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    db = mongo_client['aquasense_db']
    mongo_client.server_info() # Ping test
    print(">>> Success: Connected securely to MongoDB Atlas cluster.")
except Exception as e:
    print(f">>>> Warning: MongoDB database connection failed: {e}")
    db = None

# ==============================================================================
# 3. PYDANTIC SCHEMAS (Data Validation Layouts)
# ==============================================================================
class TelemetryPayload(BaseModel):
    device_id: str = Field(..., example="ESP32_POND_01")
    temperature: float = Field(..., example=28.5)
    ph: float = Field(..., example=7.2)
    turbidity: float = Field(..., example=15.0)

# ==============================================================================
# 4. API ENDPOINTS STRATEGY (Section 3.9.1)
# ==============================================================================

@app.get("/")
def root_check():
    return {"status": "Online", "system": "AquaSense API Core (FastAPI)"}

# Telemetry Endpoint: Receives JSON data from your ESP32 Nodes
@app.post("/telemetry", status_code=status.HTTP_201_CREATED)
def receive_telemetry(payload: TelemetryPayload):
    if db is None:
        raise HTTPException(status_code=500, detail="Database connection is unavailable.")
    
    try:
        # Convert Pydantic model to a standard dictionary document for MongoDB
        telemetry_doc = payload.dict()
        telemetry_doc["timestamp"] = datetime.now()
        
        # Save straight into 'raw_telemetry' collection
        db['raw_telemetry'].insert_one(telemetry_doc)
        return {"message": "Telemetry packet validated and logged successfully."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Predictions Endpoint: Fetches the most recent DO prediction for the frontends
@app.get("/predict")
def get_latest_prediction():
    if db is None:
        raise HTTPException(status_code=500, detail="Database connection is unavailable.")
    
    try:
        # Pull the absolute newest log from 'prediction_logs' collection
        latest_record = db['prediction_logs'].find_one(sort=[("timestamp", -1)])
        
        if not latest_record:
            return {
                "message": "No machine learning logs compiled yet.",
                "predicted_do": 7.0, # Default safe fallback numbers for UI testing
                "status": "Stable"
            }
        
        # Format MongoDB ID tag into a web-safe string format
        latest_record["_id"] = str(latest_record["_id"])
        return latest_record
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))