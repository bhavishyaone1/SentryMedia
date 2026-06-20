import os
import re
import json
import uuid
import shutil
from pydantic import BaseModel
from fastapi import FastAPI, HTTPException, status, UploadFile, File
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import joblib
import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
import sqlite3
import urllib.request
from html.parser import HTMLParser

# Schema for URL Scan request
class UrlPredictRequest(BaseModel):
    url: str

# Helper class to extract raw readable text from HTML webpages
class HTMLTextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.result = []
        self.ignore = False
        self.current_title = []
        self.in_title = False
        
    def handle_starttag(self, tag, attrs):
        if tag in ['script', 'style', 'head', 'nav', 'footer', 'header', 'noscript', 'iframe']:
            self.ignore = True
        if tag == 'title':
            self.in_title = True
            
    def handle_endtag(self, tag):
        if tag in ['script', 'style', 'head', 'nav', 'footer', 'header', 'noscript', 'iframe']:
            self.ignore = False
        if tag == 'title':
            self.in_title = False
            
    def handle_data(self, data):
        if self.in_title:
            self.current_title.append(data)
        elif not self.ignore:
            self.result.append(data)
            
    def get_text(self):
        return " ".join(" ".join(self.result).split())
        
    def get_title(self):
        return "".join(self.current_title).strip()

# Import database functions
from backend.database import (
    init_db, 
    log_prediction, 
    log_image_prediction, 
    log_video_prediction,
    update_feedback, 
    update_image_feedback,
    update_video_feedback,
    get_prediction_history, 
    get_image_prediction_history,
    get_video_prediction_history,
    delete_prediction, 
    delete_image_prediction,
    delete_video_prediction,
    clear_all_history, 
    clear_all_image_history,
    clear_all_video_history,
    get_db_stats
)

# Import forensics modules
from backend.forensics import (
    analyze_image_forensics, 
    analyze_video_forensics, 
    setup_forensic_directories
)

app = FastAPI(
    title="SentryText & Media Forensics API", 
    description="API for detecting spam text, manipulated images (ELA), and edited videos."
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create folders for uploads and ELA output
setup_forensic_directories()

# Constants & Preprocessing Fallbacks for Text
FALLBACK_STOPWORDS = set([
    'i', 'me', 'my', 'myself', 'we', 'our', 'ours', 'ourselves', 'you', "you're", "you've", "you'll", "you'd",
    'your', 'yours', 'yourself', 'yourselves', 'he', 'him', 'his', 'himself', 'she', "she's", 'her', 'hers',
    'herself', 'it', "it's", 'its', 'itself', 'they', 'them', 'their', 'theirs', 'themselves', 'what', 'which',
    'who', 'whom', 'this', 'that', "that'll", 'these', 'those', 'am', 'is', 'are', 'was', 'were', 'be', 'been',
    'being', 'have', 'has', 'had', 'having', 'do', 'does', 'did', 'doing', 'a', 'an', 'the', 'and', 'but', 'if',
    'or', 'because', 'as', 'until', 'while', 'of', 'at', 'by', 'for', 'with', 'about', 'against', 'between',
    'into', 'through', 'during', 'before', 'after', 'above', 'below', 'to', 'from', 'up', 'down', 'in', 'out',
    'on', 'off', 'over', 'under', 'again', 'further', 'then', 'once', 'here', 'there', 'when', 'where', 'why',
    'how', 'all', 'any', 'both', 'each', 'few', 'more', 'most', 'other', 'some', 'such', 'no', 'nor', 'not',
    'only', 'own', 'same', 'so', 'than', 'too', 'very', 's', 't', 'can', 'will', 'just', 'don', "don't", 'should',
    "should've", 'now', 'd', 'll', 'm', 'o', 're', 've', 'y', 'ain', 'aren', "aren't", 'couldn', "couldn't",
    'didn', "didn't", 'doesn', "doesn't", 'hadn', "hadn't", 'hasn', "hasn't", 'haven', "haven't", 'isn', "isn't",
    'ma', 'mightn', "mightn't", 'mustn', "mustn't", 'needn', "needn't", 'shan', "shan't", 'shouldn', "shouldn't",
    'wasn', "wasn't", 'weren', "weren't", 'won', "won't", 'wouldn', "wouldn't"
])

stop_words = FALLBACK_STOPWORDS
stemmer = None

# Attempt to load NLTK resources for token matching
try:
    import nltk
    from nltk.corpus import stopwords
    from nltk.stem import PorterStemmer
    nltk.download('stopwords', quiet=True)
    nltk.download('punkt', quiet=True)
    stop_words = set(stopwords.words('english'))
    stemmer = PorterStemmer()
    print("NLTK loaded successfully in API.")
except Exception as e:
    print(f"Using fallback text preprocessing in API: {e}")

# Global model variables
pipeline = None
metadata = None
word_coefficients = {}

def load_model_resources():
    global pipeline, metadata, word_coefficients
    pipeline_path = 'models/spam_detector_pipeline.joblib'
    metadata_path = 'models/metadata.json'
    coef_path = 'models/coefficients.json'
    
    if os.path.exists(pipeline_path):
        try:
            pipeline = joblib.load(pipeline_path)
            print("Loaded pipeline successfully.")
        except Exception as e:
            print(f"Error loading pipeline: {e}")
            pipeline = None
            
    if os.path.exists(metadata_path):
        try:
            with open(metadata_path, 'r') as f:
                metadata = json.load(f)
            print("Loaded model metadata.")
        except Exception as e:
            print(f"Error loading metadata: {e}")
            metadata = None
            
    if os.path.exists(coef_path):
        try:
            with open(coef_path, 'r') as f:
                coef_data = json.load(f)
                word_coefficients = coef_data.get("word_coefficients", {})
            print("Loaded word coefficients for Logistic Regression explanation.")
        except Exception as e:
            print(f"Error loading coefficients: {e}")
            word_coefficients = {}

# Initialize database on startup
@app.on_event("startup")
def startup_event():
    init_db()
    load_model_resources()

# Request schemas
class PredictRequest(BaseModel):
    text: str

class FeedbackRequest(BaseModel):
    record_id: int
    is_correct: bool

def preprocess_text(text: str):
    if not isinstance(text, str):
        return ""
    text = text.lower()
    text = re.sub(r'[^a-z\s]', '', text)
    words = text.split()
    words = [w for w in words if w not in stop_words]
    if stemmer:
        words = [stemmer.stem(w) for w in words]
    return words

# =====================================================================
# TEXT DETECTION ENDPOINTS
# =====================================================================

@app.post("/predict")
def predict(request: PredictRequest):
    global pipeline, metadata, word_coefficients
    
    if pipeline is None:
        load_model_resources()
        if pipeline is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Model not trained yet. Please run python train.py first."
            )
            
    text = request.text
    if not text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Input text cannot be empty."
        )
        
    tokens_list = preprocess_text(text)
    clean_text_str = " ".join(tokens_list)
    
    try:
        tfidf = pipeline.named_steps['tfidf']
        classifier = pipeline.named_steps['classifier']
        
        vec = tfidf.transform([clean_text_str])
        proba = pipeline.predict_proba([clean_text_str])[0]
        pred_label = "spam" if proba[1] >= 0.5 else "ham"
        confidence = float(proba[1] if pred_label == "spam" else proba[0])
        
        # Log to SQLite
        record_id = log_prediction(text, pred_label, confidence)
        
        # Calculate contributions
        feature_names = tfidf.get_feature_names_out()
        coo = vec.tocoo()
        tfidf_weights = {feature_names[col]: val for col, val in zip(coo.col, coo.data)}
        
        explanation_tokens = []
        original_words = text.split()
        
        for orig_word in original_words:
            word_clean = orig_word.lower()
            word_clean = re.sub(r'[^a-z]', '', word_clean)
            if stemmer:
                word_clean = stemmer.stem(word_clean)
                
            contribution = 0.0
            
            if word_clean in tfidf_weights:
                tfidf_val = tfidf_weights[word_clean]
                if isinstance(classifier, LogisticRegression) and word_clean in word_coefficients:
                    coef = word_coefficients[word_clean]
                    contribution = tfidf_val * coef
                elif hasattr(classifier, 'feature_log_prob_'):
                    try:
                        feature_idx = tfidf.vocabulary_.get(word_clean)
                        if feature_idx is not None:
                            nb_coef = classifier.feature_log_prob_[1][feature_idx] - classifier.feature_log_prob_[0][feature_idx]
                            contribution = tfidf_val * nb_coef
                    except Exception:
                        contribution = 0.0
            
            explanation_tokens.append({
                "original": orig_word,
                "cleaned": word_clean,
                "contribution": float(contribution)
            })
            
        return {
            "record_id": record_id,
            "prediction": pred_label,
            "confidence": confidence,
            "explanation": explanation_tokens,
            "model_type": type(classifier).__name__
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Prediction error: {str(e)}"
        )

@app.post("/predict/url")
def predict_url(request: UrlPredictRequest):
    global pipeline, metadata, word_coefficients
    
    if pipeline is None:
        load_model_resources()
        if pipeline is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Model not trained yet. Please run python train.py first."
            )
            
    url = request.url.strip()
    if not url:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="URL cannot be empty."
        )
        
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
        
    try:
        req = urllib.request.Request(
            url, 
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        )
        with urllib.request.urlopen(req, timeout=8) as response:
            html_bytes = response.read()
            try:
                html_content = html_bytes.decode('utf-8')
            except UnicodeDecodeError:
                html_content = html_bytes.decode('latin-1')
                
        parser = HTMLTextExtractor()
        parser.feed(html_content)
        extracted_text = parser.get_text()
        page_title = parser.get_title() or "Untitled Webpage"
        
        if len(extracted_text) > 15000:
            extracted_text = extracted_text[:15000]
            
        if not extracted_text.strip():
            raise ValueError("Could not extract any readable text from this webpage.")
            
        tokens_list = preprocess_text(extracted_text)
        clean_text_str = " ".join(tokens_list)
        
        tfidf = pipeline.named_steps['tfidf']
        classifier = pipeline.named_steps['classifier']
        
        vec = tfidf.transform([clean_text_str])
        proba = pipeline.predict_proba([clean_text_str])[0]
        pred_label = "spam" if proba[1] >= 0.5 else "ham"
        confidence = float(proba[1] if pred_label == "spam" else proba[0])
        
        # Log to SQLite
        log_text = f"[URL: {url}] (Title: {page_title}) - {extracted_text[:300]}"
        record_id = log_prediction(log_text, pred_label, confidence)
        
        # Calculate contributions
        feature_names = tfidf.get_feature_names_out()
        coo = vec.tocoo()
        tfidf_weights = {feature_names[col]: val for col, val in zip(coo.col, coo.data)}
        
        explanation_tokens = []
        original_words = extracted_text.split()[:400]
        
        for orig_word in original_words:
            word_clean = orig_word.lower()
            word_clean = re.sub(r'[^a-z]', '', word_clean)
            if stemmer:
                word_clean = stemmer.stem(word_clean)
                
            contribution = 0.0
            if word_clean in tfidf_weights:
                tfidf_val = tfidf_weights[word_clean]
                if isinstance(classifier, LogisticRegression) and word_clean in word_coefficients:
                    coef = word_coefficients[word_clean]
                    contribution = tfidf_val * coef
                    
            explanation_tokens.append({
                "original": orig_word,
                "cleaned": word_clean,
                "contribution": float(contribution)
            })
            
        return {
            "record_id": record_id,
            "prediction": pred_label,
            "confidence": confidence,
            "explanation": explanation_tokens,
            "model_type": type(classifier).__name__,
            "page_title": page_title,
            "extracted_snippet": extracted_text[:400] + ("..." if len(extracted_text) > 400 else "")
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Webpage analysis error: {str(e)}"
        )

@app.post("/feedback")
def feedback(request: FeedbackRequest):
    try:
        update_feedback(request.record_id, request.is_correct)
        return {"status": "success", "message": "Feedback recorded."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/history")
def get_history(limit: int = 20):
    try:
        return get_prediction_history(limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/history/{record_id}")
def delete_history_item(record_id: int):
    try:
        delete_prediction(record_id)
        return {"status": "success", "message": "Log entry deleted."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/history/clear")
def clear_history():
    try:
        clear_all_history()
        return {"status": "success", "message": "All text history cleared."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# =====================================================================
# IMAGE FORENSICS ENDPOINTS
# =====================================================================

@app.post("/predict/image")
async def predict_image(file: UploadFile = File(...)):
    valid_image_extensions = ('.jpg', '.jpeg', '.png', '.webp', '.bmp', '.gif')
    if not file.content_type.startswith("image/") and not file.filename.lower().endswith(valid_image_extensions):
        raise HTTPException(status_code=400, detail="Uploaded file is not a supported image format.")
        
    unique_filename = f"{uuid.uuid4()}_{file.filename}"
    file_path = os.path.join("data/uploads", unique_filename)
    
    try:
        # Save uploaded image to disk
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        # Run forensics ELA
        prediction, confidence, ela_path, metadata = analyze_image_forensics(file_path, unique_filename)
        
        # Log to database
        record_id = log_image_prediction(
            filename=file.filename,
            prediction=prediction,
            confidence=confidence,
            ela_path=ela_path,
            metadata_json=json.dumps(metadata)
        )
        
        # We can clean up the original upload to save space, keeping the ELA output in data/ela
        if os.path.exists(file_path):
            os.remove(file_path)
            
        return {
            "record_id": record_id,
            "prediction": prediction,
            "confidence": confidence,
            "ela_path": ela_path,
            "metadata": metadata
        }
    except Exception as e:
        # Clean up on error
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Image analysis error: {str(e)}")

@app.post("/feedback/image")
def feedback_image(request: FeedbackRequest):
    try:
        update_image_feedback(request.record_id, request.is_correct)
        return {"status": "success", "message": "Image feedback recorded."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/history/image")
def get_image_history(limit: int = 20):
    try:
        return get_image_prediction_history(limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/history/image/{record_id}")
def delete_image_history_item(record_id: int):
    try:
        # Get record detail to delete the ELA image from disk
        conn = sqlite3.connect('data/spam_history.db')
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT ela_path FROM image_predictions WHERE id = ?", (record_id,))
        row = cursor.fetchone()
        conn.close()
        
        if row and row["ela_path"]:
            # Convert /static/ela/filename.jpg to local path data/ela/filename.jpg
            basename = os.path.basename(row["ela_path"])
            local_path = os.path.join("data/ela", basename)
            if os.path.exists(local_path):
                os.remove(local_path)
                
        delete_image_prediction(record_id)
        return {"status": "success", "message": "Image log entry deleted."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/history/image/clear")
def clear_image_history():
    try:
        # Delete ELA files in folder
        ela_dir = "data/ela"
        if os.path.exists(ela_dir):
            for f in os.listdir(ela_dir):
                if f.endswith('.jpg'):
                    os.remove(os.path.join(ela_dir, f))
                    
        clear_all_image_history()
        return {"status": "success", "message": "All image history cleared."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# =====================================================================
# VIDEO FORENSICS ENDPOINTS
# =====================================================================

@app.post("/predict/video")
async def predict_video(file: UploadFile = File(...)):
    # Support major video containers
    valid_extensions = ('.mp4', '.mov', '.avi', '.mkv', '.m4v')
    if not file.content_type.startswith("video/") and not file.filename.lower().endswith(valid_extensions):
        raise HTTPException(status_code=400, detail="Uploaded file is not a supported video format.")
        
    unique_filename = f"{uuid.uuid4()}_{file.filename}"
    file_path = os.path.join("data/uploads", unique_filename)
    
    try:
        # Save video file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        # Run forensics
        prediction, confidence, metadata = analyze_video_forensics(file_path)
        
        # Log to database
        record_id = log_video_prediction(
            filename=file.filename,
            prediction=prediction,
            confidence=confidence,
            metadata_json=json.dumps(metadata)
        )
        
        # Clean up saved video file to save disk space
        if os.path.exists(file_path):
            os.remove(file_path)
            
        return {
            "record_id": record_id,
            "prediction": prediction,
            "confidence": confidence,
            "metadata": metadata
        }
    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Video analysis error: {str(e)}")

@app.post("/feedback/video")
def feedback_video(request: FeedbackRequest):
    try:
        update_video_feedback(request.record_id, request.is_correct)
        return {"status": "success", "message": "Video feedback recorded."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/history/video")
def get_video_history(limit: int = 20):
    try:
        return get_video_prediction_history(limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/history/video/{record_id}")
def delete_video_history_item(record_id: int):
    try:
        delete_video_prediction(record_id)
        return {"status": "success", "message": "Video log entry deleted."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/history/video/clear")
def clear_video_history():
    try:
        clear_all_video_history()
        return {"status": "success", "message": "All video history cleared."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# =====================================================================
# GENERAL & STATIC SERVER ENDPOINTS
# =====================================================================

@app.get("/metrics")
def get_metrics():
    global metadata
    if metadata is None:
        load_model_resources()
        
    db_stats = get_db_stats()
    
    return {
        "model_metadata": metadata,
        "database_stats": db_stats
    }

# Mount static folders
app.mount("/static/ela", StaticFiles(directory="data/ela"), name="static_ela")
app.mount("/static", StaticFiles(directory="frontend"), name="static")

@app.get("/")
def read_root():
    index_path = "frontend/index.html"
    if os.path.exists(index_path):
        return FileResponse(index_path)
    else:
        return {
            "status": "online",
            "message": "SentryText & Media Forensics API is running! Visit /docs for Swagger."
        }
