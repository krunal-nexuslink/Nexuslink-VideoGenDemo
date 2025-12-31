import re
import os
from dotenv import load_dotenv
import requests
import json
import sys
import base64
import requests
from io import BytesIO
from PIL import Image
import os
from openai import OpenAI
sys.path.append(".")  # Add parent directory to sys.path to access app module
from app.prompts.prompts import video_enhancer_prompt, prompt_generator
from app.utils.logger import get_logger

load_dotenv(override=True)  # Load environment variables from .env file
# Create logger for current module
logger = get_logger(__name__)
    
client = OpenAI(
    base_url="https://api.siliconflow.com/v1",
    api_key="sk-qclrfvpmjhbslcvgyjkhahzxhmuwxaesshfjmhbndoeevgro",
)

def generate_prompt(image_file: str) -> str:
    """
    Generate the prompt to make a video based on the provided image.
    
    :param base64_image: image converted into base64 string
    :type base64_image: str
    :return: generated prompt
    :rtype: str
    """
    try:
        logger.info("Generating prompt for image")
        response = client.chat.completions.create(
            model="Qwen/Qwen2.5-VL-7B-Instruct",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": prompt_generator
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_file}"
                            }
                        }
                    ]
                }
            ],
        )
        prompt = response.choices[0].message.content
        logger.info("Prompt generated successfully.")
        logger.info(f"Generated Prompt: {prompt}")
        return prompt
    except Exception as e:
        logger.error(f"Error generating prompt: {e}")
        return ""

def enhance_prompt(image_file: str, user_prompt: str) -> str:
    try:

        logger.info("Enhancing prompt for image")
        response = client.chat.completions.create(
            model="Qwen/Qwen2.5-VL-7B-Instruct",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": video_enhancer_prompt.format(user_prompt=user_prompt)
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_file}"
                            }
                        }
                    ]
                }
            ],
        )
        enhanced = response.choices[0].message.content
        # Remove 'Enhanced Prompt: ' if it exists
        enhanced = re.sub(r'^Enhanced\s+[Pp]rompt:\s*', '', enhanced.strip())
        logger.info("Prompt enhanced successfully.")
        logger.info(f"Enhanced Prompt: {enhanced}")
        return enhanced
    except Exception as e:
        logger.error(f"Error enhancing prompt: {e}")
        return user_prompt

def test_model(image_file: str, user_prompt: str):
    # Read and encode local image
    with open(image_file, "rb") as image_file:
        base64_image = base64.b64encode(image_file.read()).decode('utf-8')

    response = client.chat.completions.create(
        model="Qwen/Qwen2.5-VL-7B-Instruct",
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "Describe this image"
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{base64_image}"
                        }
                    }
                ]
            }
        ],
    )
    print(f"Response: {response}")
    content = response.choices[0].message.content

    return content

if __name__ == "__main__":
    # Example usage
    # image_path = "/var/www/html_new/AI_Video_Generation/Demo_UI_images/boat.jpg"
    image_url = "https://videogendemo.s3.ap-south-1.amazonaws.com/Images_video_gen_demo/20251231_160129_4c8a59fe_Bad+Dragon.jpeg"
    user_prompt = "elephant dances"
    image_path = "/home/nls189/Pictures/Kids_Drawings/Demo_UI_images/20251113_170801_afd63f82_Elefant2.jpeg"
    # with open(image_path, "rb") as img_file:
    #     # base64_image = base64.b64encode(img_file.read()).decode('utf-8')
    #     image_bytes = img_file.read()
    
    generated_prompt = generate_prompt(image_file=image_path)
    # enhanced_prompt = enhance_prompt(image_file=image_path, user_prompt=user_prompt)
    # print("Enhanced Prompt:", enhanced_prompt)
