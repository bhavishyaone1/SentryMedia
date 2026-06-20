import os
import zipfile
import urllib.request
import json
import re
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
from sklearn.pipeline import Pipeline
import joblib

# Fallback English Stopwords if NLTK is unavailable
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

def setup_directories():
    os.makedirs('data', exist_ok=True)
    os.makedirs('models', exist_ok=True)
    os.makedirs('backend', exist_ok=True)
    os.makedirs('frontend', exist_ok=True)

def download_dataset():
    zip_path = 'data/sms_spam_collection.zip'
    extracted_dir = 'data/extracted'
    os.makedirs(extracted_dir, exist_ok=True)
    
    # Check if data already exists
    data_file_path = os.path.join(extracted_dir, 'SMSSpamCollection')
    if os.path.exists(data_file_path):
        print("Dataset already downloaded and extracted.")
        return data_file_path
        
    url = "https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip"
    print(f"Downloading dataset from {url}...")
    try:
        urllib.request.urlretrieve(url, zip_path)
        print("Download complete. Extracting file...")
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(extracted_dir)
        print("Extraction complete.")
        return data_file_path
    except Exception as e:
        print(f"Error downloading UCI dataset: {e}")
        # Try fallback URL (old UCI path)
        fallback_url = "https://archive.ics.uci.edu/ml/machine-learning-databases/00228/smsspamcollection.zip"
        print(f"Trying fallback URL: {fallback_url}...")
        try:
            urllib.request.urlretrieve(fallback_url, zip_path)
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(extracted_dir)
            print("Extraction from fallback URL complete.")
            return data_file_path
        except Exception as ex:
            print(f"Failed download from fallback: {ex}")
            raise ex

def load_nltk_resources():
    try:
        import nltk
        print("Downloading NLTK stopwords and punkt...")
        nltk.download('stopwords', quiet=True)
        nltk.download('punkt', quiet=True)
        from nltk.corpus import stopwords
        from nltk.stem import PorterStemmer
        stop_words = set(stopwords.words('english'))
        stemmer = PorterStemmer()
        print("NLTK loaded successfully.")
        return stop_words, stemmer
    except Exception as e:
        print(f"Using fallback text preprocessing (NLTK not fully installed/downloadable): {e}")
        # Simple porter stemmer implementation or no stemmer
        return FALLBACK_STOPWORDS, None

def preprocess_text(text, stop_words, stemmer):
    if not isinstance(text, str):
        return ""
    # Lowercase
    text = text.lower()
    # Remove punctuation, special characters, and digits
    text = re.sub(r'[^a-z\s]', '', text)
    # Tokenize by simple splitting
    words = text.split()
    # Remove stopwords
    words = [w for w in words if w not in stop_words]
    # Stemming (if stemmer available)
    if stemmer:
        words = [stemmer.stem(w) for w in words]
    return " ".join(words)

def main():
    setup_directories()
    
    # Download dataset
    data_path = download_dataset()
    
    # Load dataset
    print("Loading data...")
    # The file has no header, tab-separated, columns are label and message
    df = pd.read_csv(data_path, sep='\t', header=None, names=['label', 'message'], encoding='utf-8')
    print(f"Dataset shape: {df.shape}")
    print("Class Balance:")
    print(df['label'].value_counts())
    
    # Clean and preprocess text
    stop_words, stemmer = load_nltk_resources()
    print("Preprocessing messages...")
    df['clean_message'] = df['message'].apply(lambda x: preprocess_text(x, stop_words, stemmer))
    
    # Split dataset
    # We mapping: ham -> 0, spam -> 1
    df['target'] = df['label'].map({'ham': 0, 'spam': 1})
    
    X_train, X_test, y_train, y_test = train_test_split(
        df['clean_message'], df['target'], test_size=0.2, random_state=42, stratify=df['target']
    )
    print(f"Train size: {len(X_train)}, Test size: {len(X_test)}")
    
    # We will build and compare models:
    # 1. Multinomial Naive Bayes
    # 2. Logistic Regression
    # 3. Random Forest
    
    models = {
        "Naive Bayes": MultinomialNB(alpha=0.1),
        "Logistic Regression": LogisticRegression(class_weight='balanced', C=5.0, solver='liblinear', random_state=42),
        "Random Forest": RandomForestClassifier(n_estimators=100, random_state=42)
    }
    
    saved_pipeline = None
    saved_metrics = {}
    saved_model_name = "Logistic Regression"
    
    for name, clf in models.items():
        print(f"\nTraining {name}...")
        pipeline = Pipeline([
            ('tfidf', TfidfVectorizer(max_features=5000, ngram_range=(1, 2))),
            ('classifier', clf)
        ])
        
        pipeline.fit(X_train, y_train)
        predictions = pipeline.predict(X_test)
        
        acc = accuracy_score(y_test, predictions)
        prec = precision_score(y_test, predictions)
        rec = recall_score(y_test, predictions)
        f1 = f1_score(y_test, predictions)
        cm = confusion_matrix(y_test, predictions).tolist()
        
        print(f"{name} Metrics:")
        print(f"  Accuracy:  {acc:.4f}")
        print(f"  Precision: {prec:.4f}")
        print(f"  Recall:    {rec:.4f}")
        print(f"  F1 Score:  {f1:.4f}")
        
        metrics = {
            "accuracy": acc,
            "precision": prec,
            "recall": rec,
            "f1_score": f1,
            "confusion_matrix": cm
        }
        
        if name == "Logistic Regression":
            saved_pipeline = pipeline
            saved_metrics = metrics
            
    print(f"\nSelected Model for Production: {saved_model_name} (chosen for high F1 score and direct coefficient-based explainability)")
    
    # Save the selected pipeline and its metrics
    model_save_path = 'models/spam_detector_pipeline.joblib'
    print(f"Saving production pipeline to {model_save_path}...")
    joblib.dump(saved_pipeline, model_save_path)
    
    # Save training configurations/metadata
    metadata = {
        "model_name": saved_model_name,
        "metrics": saved_metrics,
        "class_balance": df['label'].value_counts().to_dict(),
        "total_records": len(df)
    }
    
    with open('models/metadata.json', 'w') as f:
        json.dump(metadata, f, indent=4)
    print("Metadata and metrics saved to models/metadata.json.")
    
    # Save mapping of vocabulary coefficients for the saved Logistic Regression model
    print("Extracting Logistic Regression coefficients for exact word explanations...")
    tfidf = saved_pipeline.named_steps['tfidf']
    lr = saved_pipeline.named_steps['classifier']
    
    feature_names = tfidf.get_feature_names_out()
    coefficients = lr.coef_[0]
    
    # Create dictionary of word -> coefficient
    word_coefs = {word: float(coef) for word, coef in zip(feature_names, coefficients)}
    
    # Save intercept too
    intercept = float(lr.intercept_[0])
    
    explainability_data = {
        "intercept": intercept,
        "word_coefficients": word_coefs
    }
    
    with open('models/coefficients.json', 'w') as f:
        json.dump(explainability_data, f, indent=4)
    print("Logistic Regression coefficients saved to models/coefficients.json.")

if __name__ == "__main__":
    main()
