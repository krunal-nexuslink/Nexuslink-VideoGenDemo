import io
import os
import cv2
import time
import base64
import sys
import numpy as np
from PIL import Image
from app.utils.logger import get_logger

sys.path.append(".")
logger = get_logger(__name__)

# Suppress warnings
# os.environ['ORT_LOGGING_LEVEL'] = '3'

def detect_paper_boundaries(img, debug=False):
    """
    Detect paper boundaries using color/edge detection
    Returns the largest rectangle containing only paper
    
    Args:
        img: uint8 Input image as a numpy array
        debug: bool If True, saves intermediate images for debugging
    
    Returns:
        tuple: (x, y, w, h) coordinates of paper rectangle, or None
    """
    
    # Read image
    # img = cv2.imread(image_path)
    if img is None:
        logger.error("✗ Could not read image")
        return None
    
    original = img.copy()
    h, w = img.shape[:2]
    
    # Convert to grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # Method 1: Use Canny edge detection
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blurred, 50, 150)
    
    # Dilate edges to connect nearby edges
    kernel = np.ones((5, 5), np.uint8)
    dilated = cv2.dilate(edges, kernel, iterations=2)
    

    if debug:
        cv2.imwrite('debug_1_edges.jpg', edges)
        cv2.imwrite('debug_2_dilated.jpg', dilated)
    
    # Find contours
    contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    if not contours:
        logger.error("✗ No contours found")
        return None
    
    # Find the largest contour (should be the paper)
    largest_contour = max(contours, key=cv2.contourArea)
    contour_area = cv2.contourArea(largest_contour)
    image_area = h * w
    
    # Get bounding rectangle
    x, y, rect_w, rect_h = cv2.boundingRect(largest_contour)

    # Check if contour is reasonable size (should be at least 30% of image)
    if contour_area < image_area * 0.3:
        logger.warning("⚠ Largest contour too small, might not be paper")
        if debug:
            debug_img = original.copy()
            cv2.drawContours(debug_img, [largest_contour], -1, (0, 255, 0), 3)
            cv2.rectangle(debug_img, (x, y), (x + rect_w, y + rect_h), (255, 0, 0), 3)
            cv2.imwrite('debug_3_contours.jpg', debug_img)
        return None
    
    if debug:
        debug_img = original.copy()
        cv2.drawContours(debug_img, [largest_contour], -1, (0, 255, 0), 3)
        cv2.rectangle(debug_img, (x, y), (x + rect_w, y + rect_h), (255, 0, 0), 3)
        cv2.imwrite('debug_3_contours.jpg', debug_img)
    
    # Now find the largest inscribed rectangle
    # Shrink from edges until we're fully inside the paper
    
    # Create mask from contour
    mask = np.zeros((h, w), dtype=np.uint8)
    cv2.drawContours(mask, [largest_contour], -1, 255, -1)
    
    if debug:
        cv2.imwrite('debug_4_mask.jpg', mask)
    
    # Scan from edges to find solid paper boundaries
    # Replace everything after "# Scan from edges to find solid paper boundaries" 
    # up to "# Additional shrink to be safe"

    # IMPROVED: More lenient scanning - use median instead of edge-by-edge
    # This is more robust to noise in the edge detection mask

    # Instead of scanning row-by-row, find where most of the paper content is
    # Use column/row sums to find boundaries

    # Create row and column sums
    row_sums = np.sum(mask > 0, axis=1)  # Sum across width for each row
    col_sums = np.sum(mask > 0, axis=0)  # Sum across height for each column

    # Find the region where we have significant paper content
    # Use a lower threshold: 50% instead of 95%
    width_threshold = rect_w * 0.5   # 50% of width should have paper
    height_threshold = rect_h * 0.5  # 50% of height should have paper

    # Top edge - find first row with enough paper content
    for y_top in range(y, min(y + rect_h, h)):
        if row_sums[y_top] > width_threshold:
            y = y_top
            break

    # Bottom edge - find last row with enough paper content  
    for y_bottom in range(min(y + rect_h - 1, h - 1), y, -1):
        if row_sums[y_bottom] > width_threshold:
            rect_h = y_bottom - y + 1
            break

    # Left edge - find first column with enough paper content
    for x_left in range(x, min(x + rect_w, w)):
        if col_sums[x_left] > height_threshold:
            x = x_left
            break

    # Right edge - find last column with enough paper content
    for x_right in range(min(x + rect_w - 1, w - 1), x, -1):
        if col_sums[x_right] > height_threshold:
            rect_w = x_right - x + 1
            break

    # CONSERVATIVE shrink: only 1% from each edge (was 2%)
    shrink_x = int(rect_w * 0.01)
    shrink_y = int(rect_h * 0.01)

    x += shrink_x
    y += shrink_y
    rect_w -= 2 * shrink_x
    rect_h -= 2 * shrink_y
    
    # Validate dimensions
    if rect_w <= 0 or rect_h <= 0:
        # logger.error("✗ Invalid dimensions after shrinking")
        return None
    
    if debug:
        final_debug = original.copy()
        cv2.rectangle(final_debug, (x, y), (x + rect_w, y + rect_h), (0, 0, 255), 3)
        cv2.imwrite('debug_5_final_crop.jpg', final_debug)
    
    return (x, y, rect_w, rect_h)


def pil_image_to_base64(img: Image.Image, format="JPEG") -> str:
    buffered = io.BytesIO()
    img.save(buffered, format=format)
    return base64.b64encode(buffered.getvalue()).decode('utf-8')

def pil_image_to_bytes(pil_image: Image.Image) -> bytes:
    buffered = io.BytesIO()
    pil_image.save(buffered, format="JPEG")
    cropped_bytes = buffered.getvalue()
    return cropped_bytes

def crop_paper_directly(img, debug=False):
    """
    Directly detect and crop to paper boundaries without background removal
    
    Args:
        image_path: Input image path
        : Output image path
        debug: Save debug images
    
    Returns:
        PIL.Image or None
    """
    
    # logger.info(f"📄 Detecting paper boundaries...")
    
    # Detect paper boundaries
    rect = detect_paper_boundaries(img, debug=debug)
    
    if rect is None:
        logger.error("✗ Could not detect paper boundaries")
        return None
    
    x, y, w, h = rect
    
    # Load image and crop
    # img = cv2.imread(image_path)
    # original_h, original_w = img.shape[:2]

    # Calculate removed pixels
    # removed_top = y
    # removed_bottom = original_h - (y + h)
    # removed_left = x
    # removed_right = original_w - (x + w)

    # Limit cropping to 20% of each side
    # max_crop_top = int(original_h * 0.2)
    # max_crop_bottom = int(original_h * 0.2)
    # max_crop_left = int(original_w * 0.2)
    # max_crop_right = int(original_w * 0.2)

    # # Adjust top
    # if removed_top > max_crop_top:
    #     y = max_crop_top
    #     h = h + (removed_top - max_crop_top)
    # # Adjust bottom
    # if removed_bottom > max_crop_bottom:
    #     h = h + (removed_bottom - max_crop_bottom)
    # # Adjust left
    # if removed_left > max_crop_left:
    #     x = max_crop_left
    #     w = w + (removed_left - max_crop_left)
    # # Adjust right
    # if removed_right > max_crop_right:
    #     w = w + (removed_right - max_crop_right)

    cropped = img[y:y+h, x:x+w]  
    # logger.info(f"✓ Success! Cropped to paper: {img.shape[1]}x{img.shape[0]} → {w}x{h}")
    # logger.info(f"   Removed: {img.shape[1] - w}px width, {img.shape[0] - h}px height")
    
    # Convert to PIL and base64 for consistency
    pil_image = Image.fromarray(cv2.cvtColor(cropped, cv2.COLOR_BGR2RGB))
    # base64_cropped = pil_image_to_base64(pil_image)
    cropped_bytes = pil_image_to_bytes(pil_image)
    # return base64_cropped
    return cropped_bytes


def detect_background_based_on_brightness_diff(img, brightness_threshold=56.76):
    """
    Your existing brightness detection function
    
    Args:
        img: Numpy array with datatype uint8
        brightness_threshold: float
        
    returns:
        bool: True if background detected, False otherwise
    """
    if img is None:
        return False
    
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape

    edge_width = max(10, int(min(h, w) * 0.08))

    edge_regions = np.concatenate([
        img[:edge_width, :].reshape(-1, 3),
        img[-edge_width:, :].reshape(-1, 3),
        img[:, :edge_width].reshape(-1, 3),
        img[:, -edge_width:].reshape(-1, 3)
    ])

    center_h_start, center_h_end = h // 3, 2 * h // 3
    center_w_start, center_w_end = w // 3, 2 * w // 3
    center_region = img[center_h_start:center_h_end, center_w_start:center_w_end]
    
    if center_region.size > 0:
        center_mean = np.mean(center_region)
        edge_mean = np.mean(edge_regions)
        brightness_diff = abs(center_mean - edge_mean)
    else:
        brightness_diff = 0

    has_background = brightness_diff > brightness_threshold
    # logger.info(f"Brightness difference: {brightness_diff:.2f} (threshold: {brightness_threshold})")
    return has_background


def image_bytes_to_cv2_image(image_bytes: bytes):

    np_arr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    return img  # This is a NumPy array compatible with OpenCV


def crop_image(image_bytes, brightness_threshold=56.76, debug=False):
    """
    Crop the image if background is detected
    
    Args:
        image_bytes: Input image bytes
        : Output image path
        brightness_threshold: Threshold for background detection
        debug: Save debug images

    Returns:
        base64 image or dict if no cropping performed
    """
    try: 
      # Convert the image bytes to numpy array
      img = image_bytes_to_cv2_image(image_bytes)
      # Check if background exists
      has_background = detect_background_based_on_brightness_diff(img, brightness_threshold)
      
      if has_background:
          logger.info("→ Background detected - cropping to paper boundaries")
          return {"cropped_image": crop_paper_directly(img, debug=debug)}
      else:
          logger.info("No background detected")
          return {"cropped_image": None, "Message": "→ No background detected, pass the image as it is"}
      
    except Exception as e:
      logger.error(f"✗ Error during cropping: {e}")
      return {"cropped_image": None, "Message": f"✗ Error during cropping: {e}"}


if __name__ == "__main__":
    image_path = "/var/www/html_new/AI_Video_Generation/wo_background_images/20251113_022853_3c856a9f_santa_clause_and_owl.jpeg"
    # base64_image = encode_image_to_base64(image_path)
    # base64_image = base64.b64encode(open(image_path, "rb").read()).decode('utf-8')
    # decoded_bytes = base64.b64decode(base64_image)
    cropping_start_time = time.time()
    image_dir = "/var/www/html_new/AI_Video_Generation/background_images/"
    for image in os.listdir(image_dir):
        image_path = os.path.join(image_dir, image)

        with open(image_path, "rb") as img_file:
            image_bytes = img_file.read()
        result = crop_image(image_bytes=image_bytes, brightness_threshold=56.76, debug=False)
        print(f"Cropping took {time.time() - cropping_start_time} seconds.")
        if result.get("cropped_image") is None:
            print("No cropping performed.")
        else:
            # cropped_bytes = result["cropped_image"]
            # with open("cropped_output.jpg", "wb") as out_file:
            #   out_file.write(cropped_bytes)
            print("Cropping performed.")