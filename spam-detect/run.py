import os
import sys
import subprocess

def check_and_train():
    pipeline_path = 'models/spam_detector_pipeline.joblib'
    if not os.path.exists(pipeline_path):
        print("Model file not found. Running training first...")
        # Run train.py
        result = subprocess.run([sys.executable, 'train.py'], capture_output=False)
        if result.returncode != 0:
            print("Error: Model training failed.")
            sys.exit(1)
        print("Model training completed successfully.")
    else:
        print("Trained model pipeline found. Ready to start.")

def main():
    # Make sure we are in the script's directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    
    # Check if requirements need to be installed (just a quick check, in standard setup they are already installed)
    # Check model
    check_and_train()
    
    # Launch uvicorn
    print("\nStarting SentryText FastAPI Server...")
    print("Visit http://localhost:8000 in your browser to access the interface.")
    print("Visit http://localhost:8000/docs for API Swagger documentation.\n")
    
    try:
        import uvicorn
        uvicorn.run("backend.app:app", host="127.0.0.1", port=8000, reload=True)
    except ImportError:
        print("Uvicorn is not installed. Installing and running...")
        subprocess.run([sys.executable, "-m", "pip", "install", "uvicorn"])
        import uvicorn
        uvicorn.run("backend.app:app", host="127.0.0.1", port=8000, reload=True)

if __name__ == "__main__":
    main()
