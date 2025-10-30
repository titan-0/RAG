from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os
from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec
import google.generativeai as genai
from PyPDF2 import PdfReader
import uuid
from typing import List, Dict, Optional
import time

load_dotenv()

app = FastAPI(title="RAG PDF API")

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Initialize Pinecone
pc = Pinecone(api_key=os.getenv('PINECONE_API_KEY'))
PINECONE_INDEX_NAME = os.getenv('PINECONE_INDEX_NAME', 'pdf-rag')

# Check if index exists, create if not
if PINECONE_INDEX_NAME not in pc.list_indexes().names():
    pc.create_index(
        name=PINECONE_INDEX_NAME,
        dimension=384,  # all-MiniLM-L6-v2 dimension
        metric='cosine',
        spec=ServerlessSpec(
            cloud='aws',
            region='us-east-1'
        )
    )

index = pc.Index(PINECONE_INDEX_NAME)

# Initialize Gemini
genai.configure(api_key=os.getenv('GOOGLE_API_KEY'))

# Store sessions in memory
sessions: Dict[str, Dict] = {}

# Pydantic models
class QuestionRequest(BaseModel):
    session_id: str
    question: str

class QuestionResponse(BaseModel):
    answer: str
    sources: List[Dict]
    session_id: str

class UploadResponse(BaseModel):
    session_id: str
    filename: str
    page_count: int
    chunk_count: int
    message: str

# Helper functions
def split_text_into_chunks(text: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
    """Simple text chunking without LangChain"""
    chunks = []
    start = 0
    text_len = len(text)
    
    while start < text_len:
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start = end - overlap
    
    return chunks

def extract_text_from_pdf(pdf_path: str) -> tuple[str, int]:
    """Extract text from PDF file"""
    reader = PdfReader(pdf_path)
    text = ""
    for page in reader.pages:
        text += page.extract_text()
    return text, len(reader.pages)

def create_embeddings(text: str) -> List[float]:
    """Create embeddings using BM25 + simple dense representation"""
    # Create a simple TF-IDF like vector
    vector_size = 768  # Match Pinecone index dimension
    
    # Use word frequency
    words = text.lower().split()
    word_freq = {}
    for word in words:
        word_freq[word] = word_freq.get(word, 0) + 1
    
    # Create vector from word hashes
    vector = [0.0] * vector_size
    for word, freq in word_freq.items():
        # Simple hash-based feature
        hash_val = hash(word) % vector_size
        vector[hash_val] += freq
    
    # Normalize
    magnitude = sum(x * x for x in vector) ** 0.5
    if magnitude > 0:
        vector = [x / magnitude for x in vector]
    
    return vector

def create_query_embedding(text: str) -> List[float]:
    """Create query embedding (same method as document embeddings)"""
    return create_embeddings(text)

def get_gemini_response(question: str, context: str, chat_history: List[Dict] = None) -> str:
    """Get response from Gemini"""
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    prompt = f"""You are a helpful AI assistant. Answer the question based on the given context from the PDF document.

Context from PDF:
{context}

Question: {question}

Provide a clear, detailed answer based on the context. If the answer cannot be found in the context, say so politely."""

    if chat_history:
        history_text = "\n".join([f"{msg['role']}: {msg['content']}" for msg in chat_history[-5:]])
        prompt = f"Previous conversation:\n{history_text}\n\n{prompt}"
    
    response = model.generate_content(prompt)
    return response.text

# API Routes
@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/upload", response_model=UploadResponse)
async def upload_pdf(file: UploadFile = File(...)):
    try:
        print(f"[DEBUG] Starting upload for file: {file.filename}")
        
        # Validate file type
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Only PDF files are allowed")
        
        # Generate session ID
        session_id = str(uuid.uuid4())
        print(f"[DEBUG] Generated session ID: {session_id}")
        
        # Save file
        filepath = os.path.join(UPLOAD_FOLDER, f"{session_id}_{file.filename}")
        print(f"[DEBUG] Saving file to: {filepath}")
        with open(filepath, "wb") as f:
            content = await file.read()
            f.write(content)
        print(f"[DEBUG] File saved successfully")
        
        # Extract text from PDF
        print(f"[DEBUG] Extracting text from PDF...")
        text, page_count = extract_text_from_pdf(filepath)
        print(f"[DEBUG] Extracted {page_count} pages, {len(text)} characters")
        
        # Split text into chunks
        print(f"[DEBUG] Splitting text into chunks...")
        chunks = split_text_into_chunks(text, chunk_size=1000, overlap=200)
        print(f"[DEBUG] Created {len(chunks)} chunks")
        
        # Create embeddings and store in Pinecone
        vectors = []
        chunk_metadata = []
        
        print(f"[DEBUG] Creating embeddings and storing in Pinecone...")
        for i, chunk in enumerate(chunks):
            print(f"[DEBUG] Processing chunk {i+1}/{len(chunks)}")
            embedding = create_embeddings(chunk)
            vector_id = f"{session_id}_{i}"
            
            vectors.append({
                "id": vector_id,
                "values": embedding,
                "metadata": {
                    "session_id": session_id,
                    "chunk_index": i,
                    "text": chunk,
                    "filename": file.filename
                }
            })
            
            chunk_metadata.append({
                "chunk_index": i,
                "text": chunk
            })
            
            # Batch upsert every 100 vectors
            if len(vectors) >= 100:
                print(f"[DEBUG] Upserting batch of 100 vectors to Pinecone...")
                index.upsert(vectors=vectors)
                vectors = []
        
        # Upsert remaining vectors
        if vectors:
            print(f"[DEBUG] Upserting final batch of {len(vectors)} vectors to Pinecone...")
            index.upsert(vectors=vectors)
        
        print(f"[DEBUG] All vectors upserted successfully")
        
        # Store session info
        print(f"[DEBUG] Storing session info...")
        sessions[session_id] = {
            'filename': file.filename,
            'filepath': filepath,
            'page_count': page_count,
            'chunk_count': len(chunks),
            'chunks': chunk_metadata,
            'chat_history': []
        }
        
        print(f"[DEBUG] Upload completed successfully!")
        return UploadResponse(
            session_id=session_id,
            filename=file.filename,
            page_count=page_count,
            chunk_count=len(chunks),
            message="PDF uploaded and processed successfully"
        )
        
    except Exception as e:
        print(f"[ERROR] Exception occurred during upload:")
        import traceback
        traceback.print_exc()
        print(f"[ERROR] Error message: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ask", response_model=QuestionResponse)
async def ask_question(request: QuestionRequest):
    try:
        if request.session_id not in sessions:
            raise HTTPException(status_code=404, detail="Invalid session ID")
        
        session = sessions[request.session_id]
        
        # Create query embedding
        query_embedding = create_query_embedding(request.question)
        
        # Search in Pinecone
        search_results = index.query(
            vector=query_embedding,
            filter={"session_id": request.session_id},
            top_k=3,
            include_metadata=True
        )
        
        # Extract relevant contexts
        contexts = []
        sources = []
        
        for match in search_results['matches']:
            metadata = match['metadata']
            contexts.append(metadata['text'])
            sources.append({
                'chunk_index': metadata['chunk_index'],
                'content': metadata['text'][:200] + '...' if len(metadata['text']) > 200 else metadata['text'],
                'score': float(match['score'])
            })
        
        # Combine contexts
        combined_context = "\n\n".join(contexts)
        
        # Get answer from Gemini
        answer = get_gemini_response(
            request.question,
            combined_context,
            session['chat_history']
        )
        
        # Update chat history
        session['chat_history'].append({
            'role': 'user',
            'content': request.question
        })
        session['chat_history'].append({
            'role': 'assistant',
            'content': answer
        })
        
        return QuestionResponse(
            answer=answer,
            sources=sources,
            session_id=request.session_id
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/session/{session_id}")
async def delete_session(session_id: str):
    try:
        if session_id not in sessions:
            raise HTTPException(status_code=404, detail="Invalid session ID")
        
        session = sessions[session_id]
        
        # Delete uploaded file
        if os.path.exists(session['filepath']):
            os.remove(session['filepath'])
        
        # Delete vectors from Pinecone
        # Get all vector IDs for this session
        vector_ids = [f"{session_id}_{i}" for i in range(session['chunk_count'])]
        index.delete(ids=vector_ids)
        
        # Remove session
        del sessions[session_id]
        
        return {"message": "Session deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/sessions")
async def get_sessions():
    try:
        session_list = [
            {
                'session_id': sid,
                'filename': info['filename'],
                'page_count': info['page_count']
            }
            for sid, info in sessions.items()
        ]
        return {"sessions": session_list}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)
