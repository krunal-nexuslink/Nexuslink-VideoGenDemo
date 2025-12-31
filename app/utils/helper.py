import aioboto3  # Async boto3
import aiohttp  # Async HTTP client
import time
import os
import re
import sys
from datetime import datetime
import asyncio
import uuid
import base64
from io import BytesIO
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient  # Async MongoDB
from botocore.exceptions import ClientError
# from easynmt import EasyNMT
from google.cloud import translate
from google.cloud import translate_v2
sys.path.append(".")
from app.utils.crop_image import crop_image
from app.utils.logger import get_logger


load_dotenv(override=True)

# Translation model initialization
# model = EasyNMT('opus-mt')
project_id = os.getenv("PROJECT_ID") # Google Cloud Project ID
logger = get_logger(__name__)

# AWS S3 Configuration
S3_BUCKET = os.getenv("S3_BUCKET_NAME")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
AWS_ACCESS_KEY = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")

# MongoDB Configuration (Async)
MONGO_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGO_DB = os.getenv("MONGO_DB_NAME", "children_drawing_animation")

# Initialize async MongoDB client
mongo_client = AsyncIOMotorClient(MONGO_URI)
db = mongo_client[MONGO_DB]
videos_collection = db["video_gen"]

# Initialize aioboto3 session
session = aioboto3.Session(
    aws_access_key_id=AWS_ACCESS_KEY,
    aws_secret_access_key=AWS_SECRET_KEY,
    region_name=AWS_REGION
)

async def upload_to_s3_async(
    file_obj: BytesIO, 
    file_name: str, 
    content_type: str = 'video/mp4',
    folder: str = 'videos'
) -> tuple:
    """
    Async upload file to S3 and return URL
    Significantly faster than sync version for large files
    """
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_id = str(uuid.uuid4())[:8]
        s3_key = f"{folder}/{timestamp}_{unique_id}_{file_name}"
        
        # Use async context manager for S3 client
        async with session.client('s3') as s3_client:
            await s3_client.upload_fileobj(
                file_obj,
                S3_BUCKET,
                s3_key,
                ExtraArgs={'ContentType': content_type}
            )
        
        url = f"https://{S3_BUCKET}.s3.{AWS_REGION}.amazonaws.com/{s3_key}"
        logger.info(f"Successfully uploaded to S3: {s3_key}")
        return url, s3_key
    
    except ClientError as e:
        logger.error(f"S3 upload error: {e}")
        raise RuntimeError(f"Failed to upload to S3: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected S3 error: {e}")
        raise RuntimeError(f"S3 error: {str(e)}")


async def download_s3_object(url: str) -> bytes:
    """
    Download S3 object using url by extracting s3_key from the URL.
    """
    # Extract s3_key from the URL
    match = re.match(r"https://[^/]+\.s3\.[^/]+\.amazonaws\.com/(.+)", url)
    if not match:
        logger.error(f"Invalid S3 URL format: {url}")
        raise ValueError("Invalid S3 URL format")
    s3_key = match.group(1)

    async with aioboto3.Session(
        aws_access_key_id=AWS_ACCESS_KEY,
        aws_secret_access_key=AWS_SECRET_KEY,
        region_name=AWS_REGION
    ).client('s3') as s3_client:
        file_obj = BytesIO()
        await s3_client.download_fileobj(S3_BUCKET, s3_key, file_obj)
        file_obj.seek(0)
        return file_obj.read()


async def download_from_url_async(url: str, retries: int = 3, delay: int = 5) -> bytes:
    """
    Async download file from URL with retry logic.
    Much faster than requests.get() for large files

    Args:
        url (str): The URL to download from.
        retries (int): Number of retry attempts if download fails.
        delay (int): Delay in seconds between retries.

    Returns:
        bytes: The downloaded file content.

    Raises:
        RuntimeError: If download fails after all retries.
        TimeoutError: If download times out.
    """
    for attempt in range(retries):
        try:
            # Create a new aiohttp session for each attempt
            async with aiohttp.ClientSession() as session:
                # Attempt to GET the file with a timeout
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=120)) as response:
                    # Check for HTTP errors
                    if response.status != 200:
                        raise RuntimeError(f"Failed to download from {url}: status {response.status}")
                    
                    # Read and return the file content
                    content = await response.read()
                    logger.info(f"Successfully downloaded from URL: {url[:50]}...")
                    return content
                
        except aiohttp.client_exceptions.ServerDisconnectedError as e:
            # Handle server disconnects (e.g., remote server closes connection)
            logger.warning(f"Server disconnected (attempt {attempt+1}/{retries}): {e}")
            
            # If not the last attempt, wait before retrying
            if attempt < retries - 1:
                await asyncio.sleep(delay)
            else:
                # If last attempt, log and raise error
                logger.error(f"Failed to download from {url} after {retries} attempts: {e}")
                raise RuntimeError(f"Download failed: Server disconnected")
            
        except asyncio.TimeoutError:
            # Handle timeout errors
            logger.error(f"Timeout downloading from {url}")
            raise TimeoutError("Download timeout")
        except Exception as e:
            # Handle any other exceptions
            logger.error(f"Failed to download from {url}: {e}")
            raise RuntimeError(f"Download failed: {str(e)}")

async def upload_multiple_to_s3_async(files: list[tuple]) -> list[tuple]:
    """
    Upload multiple files to S3 concurrently
    Usage: [(file_obj1, name1, type1), (file_obj2, name2, type2)]
    Returns: [(url1, key1), (url2, key2)]
    """
    tasks = [
        upload_to_s3_async(file_obj, name, content_type)
        for file_obj, name, content_type in files
    ]
    return await asyncio.gather(*tasks)


async def encode_image_url_to_base64(image_url: str) -> str:
    dwnld_s3_start_time = time.time()
    image_bytes = await download_s3_object(image_url)
    logger.info(f"Download from S3 took {time.time() - dwnld_s3_start_time} seconds.")
    return base64.b64encode(image_bytes).decode('utf-8')


async def preprocess_image_chain(image_bytes, image_url = None) -> tuple:
    """Sequential chain for preprocessing the image: 
    encode the image to base64
    decode it into bytes then crop
    """
    # Check if image_url is an S3 URL or base64
    if image_url.startswith("https://") and "amazonaws.com/" in image_url:
        base64_image = await encode_image_url_to_base64(image_url)
    else:
        base64_image = image_url  # assume it's already base64
    decoded_bytes = base64.b64decode(base64_image)
    result = crop_image(image_bytes=image_bytes)
    return base64_image, decoded_bytes, result # We are saving the encoded, decoded and cropped result for further use


async def save_to_mongodb_async(data: dict) -> str:
    """
    Async save to MongoDB
    Non-blocking database operation
    """
    try:
        result = await videos_collection.insert_one(data)
        logger.info(f"Saved to MongoDB with ID: {result.inserted_id}")
        return str(result.inserted_id)
    except Exception as e:
        logger.error(f"MongoDB error: {e}")


def translate_text(text: str, target_language: str = "en") -> str:
    """
    Translate text using Cloud Translation API v3.
    """
    try:
        if text.strip() == "":
            return text  # No translation needed for empty text
        
        client = translate.TranslationServiceClient()  # v3 client
        location = "global"  # or region like "us-central1"
        parent = f"projects/{project_id}/locations/{location}"

        response = client.translate_text(
            request={
                "parent": parent,
                "contents": [text],
                "mime_type": "text/plain",  # or "text/html"
                "target_language_code": target_language,
            }
        )
                
        # translate_text returns possibly multiple translations (one per input)
        result_text = ""
        for translation in response.translations:
            result_text += translation.translated_text
        logger.info("Translation via Cloud Translation API successful: {}".format(result_text))
        return result_text
    except Exception as e:
        return text  # Fallback to original text if translation fails

def translate_text_v2(text: str, target_language: str = "en") -> str:
    """
    Translate text using Cloud Translation API v2 (Basic).
    """
    try:
        if text.strip() == "":
            return text  # No translation needed for empty text
        
        client = translate_v2.Client()  # v2 client
        
        # Translate the text
        # source_language is auto-detected if not specified
        result = client.translate(
            text,
            target_language=target_language,
            # Optional: specify source language if known
            # source_language='es',  
        )
        
        result_text = result['translatedText']
        logger.info("Translation via Cloud Translation API v2 successful: {}".format(result_text))
        return result_text
    
    except Exception as e:
        return text  # Fallback to original text if translation fails

if __name__ == "__main__":
    # import aiohttp
    # import asyncio
    # asyncio.run(download_from_url_async("https://replicate.delivery/xezq/6RQSD3cpg761Hd4tyZl51YWYGDUNoKbYxtfmkWwMlTNeNMoVA/output.mp4"))
    # Replace with your project id
    project_id = os.getenv("PROJECT_ID")
    print(translate_text_v2("elefant hopper"))
    
