import os
import logging

def get_logger(name: str) -> logging.Logger:
    # Suppress httpx warnings
    logging.getLogger("httpx").setLevel(logging.WARNING)
    
    # Setup log directory relative to this file
    log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../logs')
    os.makedirs(log_dir, exist_ok=True)
    
    # Configure log file path
    log_file = os.path.join(log_dir, "app.log")
    
    # Get logger instance
    logger = logging.getLogger(name)
    
    # Only add handlers if the logger doesn't have any
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        
        # Create formatter
        formatter = logging.Formatter("[ %(asctime)s ] %(lineno)d %(name)s - %(levelname)s - %(message)s")
        
        # Create and configure file handler
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(formatter)
        
        # Create and configure console handler
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        
        # Add both handlers
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
    
    return logger

if __name__ == "__main__":
    pass        
