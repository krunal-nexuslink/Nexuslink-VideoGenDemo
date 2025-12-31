import io
import base64
import replicate
import asyncio
import os
import time
import sys
import traceback
from typing import Optional
from dotenv import load_dotenv

sys.path.append(".")
from app.core.prompt_enhancer import enhance_prompt, generate_prompt
from app.utils.logger import get_logger
from app.utils.helper import preprocess_image_chain, translate_text
from app.utils.crop_image import crop_image

# Initialize logger
logger = get_logger(__name__)

load_dotenv()
os.environ["REPLICATE_API_TOKEN"] = os.getenv("REPLICATE_API_TOKEN")


async def generate_video(
    image_bytes: Optional[bytes] = None,
    image_file_obj: Optional[io.BytesIO] = None,
    image_url: Optional[str] = None,
    user_prompt: str = "",
    resolution: str = "720p",
    duration: int = 7
    ) -> dict:

    # Calculate the number of frames based on duration
    num_frames = duration * 16 + 1  # Assuming 16 frames per second

    # Cropping and translating user prompt for handling non-English inputs in parallel 
    encoding_start_time = time.time()
    tasks = [
        asyncio.to_thread(crop_image, image_bytes),
        asyncio.to_thread(translate_text, user_prompt)
    ]

    # Below is the old version using preprocess_image_chain
    # if not base64_image:
    #     tasks.append(preprocess_image_chain(image_url))
    # else:
    #     tasks.append(preprocess_image_chain(base64_image))

    cropped_result, translated_user_prompt = await asyncio.gather(*tasks)
    logger.info(f"Asynchronously total time taken for cropping and translation: {time.time() - encoding_start_time} seconds.")
    
    # Update the image_file to cropped image if cropping was done
    if cropped_result.get("cropped_image") is not None:
        image_bytes = cropped_result["cropped_image"]
        image_file_obj = io.BytesIO(image_bytes)
        
    base64_image = base64.b64encode(image_bytes).decode('utf-8')
    # Enhance the prompt or generate a new one
    ai_generated_prompt = enhance_prompt(image_file=base64_image, user_prompt=translated_user_prompt) if user_prompt else generate_prompt(image_file=base64_image) # This will use cropped image bytes if cropping was done otherwise original image bytes

    logger.info("Generating video for image")
    replicate_video_gen_start_time = time.time()
    output = replicate.run(
        "wan-video/wan-2.2-i2v-fast",
        input={
            "image": image_file_obj,
            "prompt": ai_generated_prompt,
            "go_fast": True,
            "num_frames": num_frames,
            "resolution": resolution if resolution in ["480p", "720p"] else "720p", # model supports only 480p and 720p
            "sample_shift": 12,
            "frames_per_second": 16,
            "interpolate_output": False,
            "lora_scale_transformer": 1,
            "lora_scale_transformer_2": 1
        }
    )
    logger.info(f"Replicate video generation took {time.time() - replicate_video_gen_start_time} seconds.")
    logger.info(f"Output Link: {output}")
    
    video_data = {
        "status": "completed",
        "cropped_image_bytes": image_bytes if cropped_result.get("cropped_image") is not None else None,
        "ai_generated_prompt": ai_generated_prompt,
        "translated_user_prompt": translated_user_prompt if translated_user_prompt else None,
        "output": str(output) # convert the url of the generated video to string
    }
    
    return video_data


if __name__ == "__main__":
    # Example usage
    # image_url = "https://ravinls.s3.ap-south-1.amazonaws.com/Images_for_video_gen/20251125_005223_4e193b22_Picture_run_and_catch.jpg"
    # user_prompt = "The q  ueen, adorned with a golden crown and a necklace, stands confidently in a static shot. Her long, flowing hair gently sways as she smiles warmly at the camera. Surrounding her are several red hearts, floating gently in the air, symbolizing love and admiration. The queen's expression shifts from a gentle smile to a more regal, composed look, as she gracefully adjusts her crown with one hand. The hearts continue to漂浮 around her, creating a serene and enchanting atmosphere."
    # user_prompt = "The queen, adorned with a golden crown and a pearl necklace, she gracefully poses for a photo towards the camera. Her long, flowing hair cascades down her shoulders, and her dress is elegantly draped in shades of pink. Surrounding her are several red hearts, symbolizing love and admiration. The queen's expression is serene and regal, capturing the essence of her royal demeanor. The background is a warm, wooden surface, adding a touch of rustic charm to the scene."
    image_path = "/home/nls189/Pictures/Kids_Drawings/Bad Dragon.jpeg"
    # image_url = "https://ravinls.s3.ap-south-1.amazonaws.com/Images_for_video_gen/20251113_170801_afd63f82_Elefant2.png"
    user_prompt = "dragon breathes"
    with open(image_path, "rb") as img_file:
        image_bytes = img_file.read()
        image_file_obj = io.BytesIO(image_bytes)

        asyncio.run(generate_video(image_bytes=image_bytes, image_file_obj=image_file_obj, user_prompt=user_prompt, resolution="480p", duration=7))
    # base64_image = base64.b64encode(open(image_path, "rb").read()).decode('utf-8')

