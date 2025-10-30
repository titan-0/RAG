# RAG PDF Question Answering System

A modern RAG (Retrieval Augmented Generation) application that allows users to upload PDF documents and ask questions about them using AI. Built with FastAPI, React, Pinecone vector database, and Google's Gemini AI.

## Features

- 📄 **PDF Upload & Processing**: Upload PDF documents and automatically extract and chunk content
- 🔍 **Semantic Search**: Uses Pinecone vector database for efficient similarity search
- 🤖 **AI-Powered Answers**: Leverages Google Gemini AI for intelligent question answering
- 💬 **Chat Interface**: Clean, Claude-like interface for natural conversations
- 📚 **Source Citations**: Get answers with relevant excerpts from your documents
- 🎯 **Context-Aware**: Maintains conversation history for better responses

## Tech Stack

### Backend
- **FastAPI**: Modern Python web framework
- **Pinecone**: Vector database for semantic search
- **Google Gemini AI**: Advanced language model for embeddings and chat
- **PyPDF2**: PDF text extraction
- **LangChain**: Text splitting utilities

### Frontend
- **React**: UI library
- **Vite**: Fast build tool
- **Axios**: HTTP client
- **Lucide React**: Icon library

## Prerequisites

- Python 3.8+
- Node.js 16+
- Google AI API Key ([Get it here](https://makersuite.google.com/app/apikey))
- Pinecone API Key ([Get it here](https://www.pinecone.io/))

## Installation

### 1. Clone or navigate to the project directory

```bash
cd RAG
```

### 2. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
copy .env.example .env

# Edit .env and add your API keys:
# GOOGLE_API_KEY=your_google_api_key_here
# PINECONE_API_KEY=your_pinecone_api_key_here
# PINECONE_INDEX_NAME=pdf-rag
```

### 3. Frontend Setup

```bash
cd ../frontend

# Install dependencies
npm install
```

## Running the Application

### Start Backend Server

```bash
cd backend
# Make sure virtual environment is activated
python app.py
```

Backend will run on `http://localhost:5000`

### Start Frontend Server

Open a new terminal:

```bash
cd frontend
npm run dev
```

Frontend will run on `http://localhost:3000`

## Usage

1. **Upload PDF**: Click the "Upload PDF" button and select a PDF file
2. **Wait for Processing**: The system will extract text, create embeddings, and store them in Pinecone
3. **Ask Questions**: Type your questions in the chat input
4. **View Answers**: Get AI-generated answers with source citations from the PDF

## API Endpoints

### `POST /upload`
Upload and process a PDF document
- **Body**: `multipart/form-data` with `file` field
- **Response**: Session ID and processing details

### `POST /ask`
Ask a question about the uploaded PDF
- **Body**: `{"session_id": "...", "question": "..."}`
- **Response**: Answer and source excerpts

### `DELETE /session/{session_id}`
Delete a session and clean up resources
- **Response**: Success message

### `GET /sessions`
Get list of active sessions
- **Response**: Array of session information

### `GET /health`
Health check endpoint
- **Response**: `{"status": "ok"}`

## Environment Variables

### Backend (.env)

```
GOOGLE_API_KEY=your_google_api_key_here
PINECONE_API_KEY=your_pinecone_api_key_here
PINECONE_INDEX_NAME=pdf-rag
```

## Project Structure

```
RAG/
├── backend/
│   ├── app.py              # FastAPI application
│   ├── requirements.txt    # Python dependencies
│   ├── .env.example       # Environment variables template
│   └── uploads/           # Uploaded PDF files (created automatically)
│
└── frontend/
    ├── src/
    │   ├── App.jsx        # Main React component
    │   ├── App.css        # Styles
    │   ├── main.jsx       # React entry point
    │   └── index.css      # Global styles
    ├── index.html         # HTML template
    ├── vite.config.js     # Vite configuration
    └── package.json       # Node dependencies
```

## How It Works

1. **PDF Upload**: User uploads a PDF file
2. **Text Extraction**: PyPDF2 extracts text from all pages
3. **Text Chunking**: LangChain splits text into manageable chunks (1000 chars with 200 overlap)
4. **Embedding Creation**: Google Gemini creates vector embeddings for each chunk
5. **Vector Storage**: Embeddings are stored in Pinecone with metadata
6. **Question Processing**: User's question is converted to an embedding
7. **Similarity Search**: Pinecone finds the most relevant chunks
8. **Answer Generation**: Gemini AI generates an answer using the relevant context
9. **Response Display**: Answer is shown with source citations

## Features in Detail

### Vector Search with Pinecone
- Creates a serverless index for fast vector similarity search
- Stores document chunks with metadata
- Filters results by session ID for multi-user support

### Google Gemini Integration
- Uses `embedding-001` model for creating embeddings
- Uses `gemini-pro` model for generating answers
- Maintains conversation context for follow-up questions

### Session Management
- Each PDF upload creates a unique session
- Sessions store file info, chunks, and chat history
- Clean deletion of resources when session ends

## Troubleshooting

### Common Issues

**Import errors in backend**
- Make sure virtual environment is activated
- Run `pip install -r requirements.txt`

**API key errors**
- Verify your `.env` file has correct API keys
- Check that `.env` is in the backend directory

**Pinecone index errors**
- The app automatically creates the index on first run
- Wait a few seconds for index initialization

**CORS errors**
- Ensure backend is running on port 5000
- Check frontend proxy configuration in `vite.config.js`

## License

MIT

## Contributing

Feel free to open issues or submit pull requests!

## Acknowledgments

- Google Gemini AI for embeddings and chat
- Pinecone for vector database
- FastAPI for the backend framework
- React for the frontend framework
