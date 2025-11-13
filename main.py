import asyncio
import os
import shutil
import uuid
import queue
from fastapi import FastAPI, File, Form, UploadFile, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from combined import ExcelMemberCompleteProcessor

# Create a directory for uploads if it doesn't exist
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = FastAPI()

@app.get("/", response_class=HTMLResponse)
async def get_root():
    """Serve the main HTML page."""
    with open("index.html") as f:
        return HTMLResponse(content=f.read())

async def run_selenium_process(file_path: str, username: str, password: str):
    """
    Generator function that runs the Selenium process and yields log messages in real-time.
    """
    log_queue = queue.Queue()
    loop = asyncio.get_running_loop()

    def log_callback(message):
        """Puts log messages into the queue."""
        log_queue.put(message)

    def process_wrapper():
        """
        Wrapper to run the blocking Selenium process and signal completion.
        """
        try:
            processor = ExcelMemberCompleteProcessor(
                file_path, 
                headless=True, 
                log_callback=log_callback
            )
            processor.process_all_members(username, password)
        except Exception as e:
            log_callback(f'<strong style="color: #ff6b6b;">An error occurred in the process: {e}</strong>')
        finally:
            # Signal that the process is finished
            log_queue.put(None)

    # Run the blocking process in a separate thread
    loop.run_in_executor(None, process_wrapper)

    try:
        yield "Initializing process...<br>"
        
        while True:
            try:
                # Check for a new message without blocking
                message = log_queue.get_nowait()
                if message is None:
                    # End of process
                    break
                yield f"{message}<br>"
            except queue.Empty:
                # No message yet, wait a bit and continue
                await asyncio.sleep(0.1)
        
    except Exception as e:
        error_message = f"An unexpected error occurred in the streaming response: {e}"
        print(error_message)
        yield f'<strong style="color: #ff6b6b;">{error_message}</strong><br>'
    finally:
        # Clean up the uploaded file
        if os.path.exists(file_path):
            os.remove(file_path)
        yield "<br><strong>Process finished. You can now close this window.</strong><br>"


@app.post("/process")
async def process_file(
    username: str = Form(...),
    password: str = Form(...),
    file: UploadFile = File(...)
):
    """
    Handle file upload and trigger the Selenium process.
    Streams back the log output.
    """
    if not file.filename.endswith('.xlsx'):
        raise HTTPException(status_code=400, detail="Invalid file type. Please upload a .xlsx file.")

    # Create a unique filename to avoid conflicts
    unique_id = uuid.uuid4()
    file_path = os.path.join(UPLOAD_DIR, f"{unique_id}-{file.filename}")

    # Save the uploaded file
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    finally:
        file.file.close()

    return StreamingResponse(run_selenium_process(file_path, username, password), media_type="text/html")

if __name__ == "__main__":
    import uvicorn
    print("Starting server. Open http://127.0.0.1:8000 in your browser.")
    uvicorn.run(app, host="127.0.0.1", port=8000)
