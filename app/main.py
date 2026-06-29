import os
import uuid
import shutil
from typing import List, Optional
from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

from app.parsers.file_parser import FileParser
from app.core.agent import FileAssistantAgent

app = FastAPI(
    title="AI File Assistant Agent",
    description="Production agent for analyzing PDF, DOCX, TXT, CSV, and Excel files.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup upload temporary directory
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

agent = FileAssistantAgent()

# Serve static files
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(os.path.join(STATIC_DIR, "css"), exist_ok=True)
os.makedirs(os.path.join(STATIC_DIR, "js"), exist_ok=True)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

class QueryRequest(BaseModel):
    question: str
    active_file_ids: Optional[List[str]] = None

@app.get("/", response_class=HTMLResponse)
async def serve_home():
    index_path = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return HTMLResponse("<h2>AI File Assistant Agent API is Running. Frontend initializing...</h2>")

@app.post("/api/upload")
async def upload_files(files: List[UploadFile] = File(...)):
    uploaded_results = []
    
    for file in files:
        file_ext = os.path.splitext(file.filename)[1].lower()
        if file_ext not in [".pdf", ".docx", ".txt", ".csv", ".xlsx", ".xls", ".md", ".log", ".json"]:
            continue
            
        file_id = str(uuid.uuid4())[:8]
        temp_file_path = os.path.join(UPLOAD_DIR, f"{file_id}_{file.filename}")
        
        try:
            with open(temp_file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
                
            parse_result = FileParser.parse_file(temp_file_path, file.filename)
            
            if parse_result["success"]:
                agent.add_document(
                    file_id=file_id,
                    metadata=parse_result["metadata"],
                    content=parse_result["content"]
                )
                uploaded_results.append({
                    "id": file_id,
                    "filename": file.filename,
                    "status": "success",
                    "metadata": parse_result["metadata"]
                })
            else:
                uploaded_results.append({
                    "filename": file.filename,
                    "status": "error",
                    "error": parse_result["error"]
                })
        except Exception as e:
            uploaded_results.append({
                "filename": file.filename,
                "status": "error",
                "error": str(e)
            })
        finally:
            if os.path.exists(temp_file_path):
                try:
                    os.remove(temp_file_path)
                except Exception:
                    pass

    return {"uploaded": uploaded_results, "active_files": agent.get_loaded_documents()}

@app.get("/api/files")
async def get_files():
    return {"files": agent.get_loaded_documents()}

@app.delete("/api/files/{file_id}")
async def delete_file(file_id: str):
    agent.remove_document(file_id)
    return {"status": "deleted", "active_files": agent.get_loaded_documents()}

@app.post("/api/query")
async def query_agent(req: QueryRequest):
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
        
    response = agent.query(req.question, req.active_file_ids)
    return response
