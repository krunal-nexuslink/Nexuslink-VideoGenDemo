import os
import cv2
import time
import asyncio
import tempfile
import sys

sys.path.append(".")
from app.utils.logger import get_logger
logger = get_logger(__name__)


def decide_scale_from_orientation(input_path:str) -> str:
    """
    Decide what resolution to scale the video to based on its orientation.

    for example: 
    - Landscape videos are scaled to 1920 width with proportional height,
    - Portrait videos are scaled to 1920 height with proportional width.
    
    :param input_path: Description
    :type input_path: str
    :return: scale string for ffmpeg
    :rtype: str
    """
    # scale_deciding_start_time = time.time()
    cap = cv2.VideoCapture(input_path)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()

    # Decide scale based on orientation
    if width >= height:
        scale = "1920:-2"   # Landscape
        # print(f"Video dimensions: {width}x{height}, chosen scale for landscape: {scale}, time taken: {time.time() - scale_deciding_start_time:.2f} seconds")
    else:
        scale = "-2:1920"   # Portrait
        # print(f"Video dimensions: {width}x{height}, chosen scale for portrait: {scale}, time taken: {time.time() - scale_deciding_start_time:.2f} seconds")
    return scale


async def _delete(paths: list[str], delay:int = 2): # wait for 2 seconds before deleting
    """
    Delete the temporary files after a delay.
    
    :param paths: list of file paths to delete
    :param delay: Delay in seconds before deleting the files
    """
    # await asyncio.sleep(delay)
    for p in paths:
        try:
            os.remove(p)
        except Exception:
            pass


async def upscale_video(video_bytes: bytes, file_name: str) -> bytes:
    """
    Upscale video using ffmpeg asynchronously.
    
    Args:
        video_bytes (bytes): Input video in bytes.
        file_name (str): Base name for temporary files.
        
    Returns: BytesIO object containing the upscaled video bytes.
    """
    try:
        # Create temp file paths
        temp_file_make_start_time = time.time()
        temp_dir = tempfile.gettempdir()
        input_path = os.path.join(temp_dir, f"input_{file_name}_upscale.mp4")
        output_path = os.path.join(temp_dir, f"output_{file_name}_upscale.mp4")

        # Write input file
        with open(input_path, "wb") as f:
            f.write(video_bytes)

        # Get video dimensions using OpenCV to decide scale if based on the orientation
        scale = decide_scale_from_orientation(input_path)

        # Run ffmpeg asynchronously
        proc = await asyncio.create_subprocess_exec(
            "ffmpeg", "-y", "-i", input_path, "-vf", f"scale={scale}", output_path,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        await proc.communicate()

        # Read output file
        with open(output_path, "rb") as f:
            upscaled_video_bytes = f.read()

        # Schedule temp file deletion in background
        asyncio.create_task(_delete([input_path, output_path]))
        logger.info(f"Upscaling time taken: {time.time() - temp_file_make_start_time}")
        return upscaled_video_bytes
    
    except Exception as e:
        logger.error(f"Upscaling error: {e}")
        return video_bytes  # Return original video bytes if any error occurs


if __name__ == "__main__":
    # Example usage
    video_path = "/var/www/html_new/AI_Video_Generation/SyngogTegn_AI/Test/videos/you_cant_see_wind_tree.mp4"
    file_name_with_ext = os.path.basename(video_path)
    file_name, ext = os.path.splitext(file_name_with_ext)
    async def main():
        with open(video_path, "rb") as f:
            video_bytes = f.read()
        
        upscaled_video_bytes = await upscale_video(video_bytes, file_name)
        
        with open(f"{file_name}_upscaled{ext}", "wb") as f:
            f.write(upscaled_video_bytes)
        
        print(f"Upscaling completed and saved to {file_name}_upscaled{ext}")
        # Check the type, size, and a sample of the upscaled_bytes variable
        print("Type:", type(upscaled_video_bytes))
        print("Size (bytes):", len(upscaled_video_bytes))

    asyncio.run(main())