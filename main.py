import time
import os 
import logging 
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from document_parser import parse_document
from ai_engine import extract_invoice_data
from database import setup_database, save_invoice_data, route_file 

#1. Initialize Logging
logging.basicConfig(
    filename = 'pipeline.log',
    level = logging.INFO,
    format = '%(asctime)s - %(levelname)s - %(message)s'
)

WATCH_DIRECTORY = "./input_docs"

def wait_for_file_transfer(filepath, timeout = 60):
    """
    Prevents the 'File Lock' crash by polling the file size.
    It waits untill the file size stops growing before releasing it to the pipeline.
    """

    historical_size = -1
    retries = 0

    while retries < timeout:
        try:
            # check the current size of the file in bytes
            current_size = os.path.getsize(filepath)

            # If the size hasnt changed since the last check, and it actually has data
            if current_size == historical_size and current_size > 0:
                return True 
            
            # Update the historical size and wait 1 second before checking again 
            historical_size = current_size
            time.sleep(1)
            retries += 1

        except PermissionError:
            # The OS has completely locked the file because it is actively writing to it.
            # We just catch the error, wait and then try again.
            time.sleep(1)
            retries += 1
        
        except FileNotFoundError:
            # The file was deleted by the user before it finished copying
            return False
    
    return False    # If it takes longer than 60 seconds( the timeout ), abort it 


class DocumentHandler(FileSystemEventHandler):
    # This method is triggered the exact millisecond the OS registers a new file
    def on_created(self, event):
        # We ignore if someone just creates an empty sub-folder
        if event.is_directory:
            return 
        
        filepath = event.src_path
        print(f"Detected new file: {filepath}. Waiting for OS transfer to complete ...")
        logging.info(f"File detected by WatchDog: {filepath}")

        # 1. Execute the file lock safety net
        if wait_for_file_transfer(filepath):
            print(f"Transfer complete. File ready for extraction: {filepath}")
            logging.info(f"File transfer verified: {filepath}")

            # Layer 2 code
            document_text = parse_document(filepath)

            if document_text:
                print("\n--------EXTARCTED PREVIEW----------")
                print(document_text[1:] + "...\n")

                # --- LAYER 3 CODE ---
                # 3. Send text to the AI for structured extraction
                extracted_json = extract_invoice_data(document_text)
                
                if extracted_json:
                    print("\n--- FINAL STRUCTURED DATA ---")
                    print(extracted_json)
                    
                    # --- LAYER 4 CODE ---
                    # 4. Save to Database
                    db_success = save_invoice_data(extracted_json)
                    
                    if db_success:
                        # 5. Move file to processed_docs
                        route_file(filepath, success=True)
                    else:
                        # Database failed, route to error
                        route_file(filepath, success=False)
                    
                else:
                    print("Moving file to /error_docs due to AI failure.")
                    route_file(filepath, success=False)
                    
            else:
                print("Moving file to /error_docs due to parsing failure.")
                route_file(filepath, success=False)

        else:
            print(f"Error: File transfer timed out or file was deleted: {filepath}")
            logging.error(f"Failed to ingest file (Timeout/Deleted): {filepath}")

    
def start_pipeline():
    # Ensure the master directories exist on startup
    os.makedirs(WATCH_DIRECTORY, exist_ok = True)
    os.makedirs("/processed_docs", exist_ok = True)
    os.makedirs("./error_docs", exist_ok = True)

    # Initialize the SQL Database
    setup_database()

    event_handler = DocumentHandler()
    observer = Observer()

    # Bind the handler to the target directory
    observer.schedule(event_handler, WATCH_DIRECTORY, recursive=False)
    observer.start()

    print(f"Data ingestion layer active. Watching  '{WATCH_DIRECTORY}'...")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down ingestion pipeline...")
        observer.stop()
        logging.info("Pipeline shut down by user.")

    observer.join()

if __name__ == '__main__':
    start_pipeline()

