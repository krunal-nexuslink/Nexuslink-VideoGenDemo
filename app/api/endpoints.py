import os
import time
import base64
import asyncio
from io import BytesIO
from datetime import datetime, timezone
from typing import Optional, Literal
from urllib import request
from fastapi import APIRouter, HTTPException, File, UploadFile, Form, Depends
from app.core.video_generator import generate_video
from app.models.schemas import VideoGenRequest, VideoGenResponse
from app.utils.logger import get_logger
from app.utils.helper import upload_to_s3_async, download_from_url_async, save_to_mongodb_async
from app.utils.upscale import upscale_video
from app.utils.nsfw_detection import detect_nsfw
from dotenv import load_dotenv

router = APIRouter()

load_dotenv()

# Initialize logger
logger = get_logger(__name__)


@router.post("/generate-video", response_model=VideoGenResponse)
async def generate_video_endpoint(
    image_file: UploadFile = File(...),
    user_prompt: str = Form(""),
    # resolution: str = Form("480p"),
    resolution: Literal["480p", "720p", "1080p"] = Form("480p"),
    duration: int = Form(7)
):
    """
    Video generation endpoint
    1. Handle image input (uploaded file)
    2. Generate video using core logic
    3. Upload generated video to S3
    4. Save metadata to MongoDB
    5. Return video URL and status
    """
    try:
        start_time = datetime.now()
        
        # Validate input
        if not image_file or not (5 <= duration <= 7):
            raise HTTPException(
                status_code=400,
                detail="wrong input: image_file is required OR duration must be between 5 and 7 seconds."
            )
        
        # ============================================
        # STEP 1: Handle image source (async)
        # ============================================
        image_s3_url = None
        if image_file:
            print("type of image_file:", type(image_file))
            # Option A: Handle multipart file upload
            print("Processing the uploaded image file...")
            try:
                # Read file into bytes
                file_bytes = await image_file.read()
                print("type of file_bytes:", type(file_bytes))
                
                file_obj = BytesIO(file_bytes)
                print("type of file_obj:", type(file_obj))

                # Upload the image to s3
                image_s3_url, image_s3_key = await upload_to_s3_async(
                    file_obj,
                    image_file.filename,
                    content_type=image_file.content_type or "image/png",
                    folder=os.getenv("S3_IMAGE_FOLDER", "input_images")
                )
                logger.info(f"✓ Image uploaded to S3: {image_s3_key}")

            except Exception as e:
                logger.error(f"Failed to process uploaded image file: {e}")
                raise HTTPException(status_code=400, detail="Invalid image file")
            
        # ============================================
        # STEP 2: Generate video (async)
        # ============================================
        logger.info("🎬 Starting video generation...")
        nsfw_detection_task = asyncio.create_task(detect_nsfw(image_bytes=file_bytes))
        video_generation_task = asyncio.create_task(generate_video(
            image_url=image_s3_url,
            image_bytes=file_bytes,
            image_file_obj=file_obj,
            user_prompt=user_prompt,
            resolution=resolution,
            duration=duration
            )
        )

        # Wait for either task to finish first
        done, pending = await asyncio.wait(
            [nsfw_detection_task, video_generation_task],
            return_when=asyncio.FIRST_COMPLETED
        )

        if nsfw_detection_task in done:
            nsfw_result, nsfw_classes = nsfw_detection_task.result()
            if nsfw_result:
                # If NSFW detected, cancel video generation
                video_generation_task.cancel()
                logger.warning(f"Aborting video generation.")
                raise HTTPException(status_code=400, detail="NSFW content detected in the image.")
            else:
                # If NSFW not detected, wait for video generation to complete
                result = await video_generation_task
        else:
            result = video_generation_task.result()
            logger.info("✓ Video generation completed")

        # ============================================
        # STEP 3: Download and upload video to S3 (async)
        # ============================================
        logger.info("📤 Uploading generated video to S3...")
        
        # Download video from generation service
        upload_tasks = []
        video_s3_key, video_s3_url = None, None # we have to asign None 
        cropped_image_s3_key, cropped_image_s3_url = None, None

        try:
            upload_s3_start_time = time.time()
            output = result["output"]
            video_content = await download_from_url_async(output)
            orig_filename = os.path.basename(image_s3_url) if image_s3_url else "input_image.jpg"
            name, ext = os.path.splitext(orig_filename)

            # Upscale the video if desired resolution is FHD
            if resolution == "1080p":
                video_content = await upscale_video(video_content, name)
            
            video_file_obj = BytesIO(video_content) # Create BytesIO object for upload

            # Upload to S3
            video_folder = os.getenv("S3_VIDEO_FOLDER", "videos")
            upload_tasks.append(upload_to_s3_async(
                video_file_obj,
                "generated_video.mp4",
                content_type="video/mp4",
                folder=video_folder
            ))

            # Upload cropped image if exists
            cropped_image_bytes = result.get("cropped_image_bytes", None)
            if cropped_image_bytes:
                cropped_image_file = BytesIO(cropped_image_bytes)

                # Generate cropped image filename
                cropped_filename = f"{name}_cropped{ext}"
                
                cropped_image_folder = os.getenv("S3_CROPPED_IMAGE_FOLDER", "cropped_images")
                upload_tasks.append(upload_to_s3_async(
                    cropped_image_file,
                    cropped_filename,
                    content_type="image/jpeg",
                    folder=cropped_image_folder
                ))

            # Run uploads in parallel
            upload_results = await asyncio.gather(*upload_tasks)

            # Assign results
            video_s3_url, video_s3_key = upload_results[0]

            # Update the 720p replicade vidoe URL to our upscaled video URL if upscaling was done
            if resolution == "1080p":
                output = video_s3_url  # Update output URL to upscaled video URL

            if cropped_image_bytes:
                cropped_image_s3_url, cropped_image_s3_key = upload_results[1]
                logger.info(f"✓ Cropped image uploaded to S3: {cropped_image_s3_key}")

            logger.info(f"Uploading files to s3 bucket took: {time.time() - upload_s3_start_time} seconds.")
        
        except Exception as e:
            logger.error(f"Failed to download/upload generated video: {e}", exc_info=True)

        # ============================================
        # STEP 4: Save metadata to MongoDB (async)
        # ============================================
        try:
            logger.info("💾 Saving metadata to MongoDB...")
            
            metadata = {
                "image_url": image_s3_url,
                "video_url": video_s3_url if video_s3_url else output,
                "cropped_image_url": cropped_image_s3_url if cropped_image_s3_url else None,
                "user_prompt": user_prompt,
                "translated_user_prompt": result.get("translated_user_prompt", ""),
                "ai_generated_prompt": result.get("ai_generated_prompt", ""),
                "resolution": resolution,
                "duration": duration,
                "status": "completed" if video_s3_url else "video_upload_failed",
                "created_at": datetime.now(timezone.utc),
                "video_s3_key": video_s3_key,
                "processing_time_seconds": (datetime.now() - start_time).total_seconds()
            }
            
            # Only save to mongoDB if video upload succeeded
            doc_id = None
            doc_id = await save_to_mongodb_async(metadata)
            metadata["_id"] = doc_id            
        except Exception as e:
            logger.error(f"Failed to save metadata to MongoDB: {e}", exc_info=True)
            metadata = {}

        # ============================================
        # STEP 5: Return response
        # ============================================
        total_time = (datetime.now() - start_time).total_seconds()
        logger.info(f"✅ Total processing time: {total_time:.2f}s")
        
        response = VideoGenResponse(
            video_url=output,
            metadata=metadata,
            status="completed" if video_s3_url else "video_upload_failed"
        )   
        
        return response
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating video: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))