import asyncio
import sys
from nudenet import NudeDetector

sys.path.append(".")
from app.utils.logger import get_logger
from app.utils.helper import download_s3_object

logger = get_logger(__name__)

async def detect_nsfw(image_bytes: bytes, image_url: str = None, score_threshold=0.6) -> tuple:
    """
    Detect if an image is NSFW using NudeDetector.
    Returns 
    tuple: (is_nsfw: bool, nsfw_classes: list of (class, score))
    """
    # Download image in bytes format
    # image = await download_s3_object(image_url)

    NSFW_CLASSES = {
        "FEMALE_BREAST_EXPOSED",
        "FEMALE_GENITALIA_EXPOSED",
        "MALE_GENITALIA_EXPOSED",
        "ANUS_EXPOSED",
        "BUTTOCKS_EXPOSED",
        # Add more if your policy requires
    }
    detector = NudeDetector()
    try:
        results = detector.detect(image_bytes)
    except Exception as e:
        logger.error(f"Error in detecting nsfw content for image with url: {image_url}: {e}")
        return False, []

    nsfw_preds = []
    # an image can have multiple detections hence we have to traverse through all results
    for r in results:
        cls = r.get("class", "")
        score = r.get("score", 0)
        if cls in NSFW_CLASSES and score >= score_threshold:
            nsfw_preds.append((cls, score))
            # Early exit if even one NSFW class is found
            logger.info(f"NSFW content detected: {nsfw_preds} for image with url: {image_url}")
            return True, nsfw_preds

    logger.info(f"No NSFW content detected for image with url: {image_url}")
    return False, nsfw_preds

if __name__ == "__main__":
    import asyncio

    test_image_url = "https://ravinls.s3.ap-south-1.amazonaws.com/Images_for_video_gen/20251113_171103_f9bd721f_Elefant4.png"
    image_path = "/var/www/html_new/AI_Video_Generation/wo_background_images/you_can't_see_wind_tree_cropped.jpeg"
    with open(image_path, "rb") as img_file:
        test_image_bytes = img_file.read()
    is_nsfw, nsfw_classes = asyncio.run(detect_nsfw(test_image_bytes, score_threshold=0.6))
    print(f"Is NSFW: {is_nsfw}, NSFW Classes: {nsfw_classes}")