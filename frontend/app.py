import streamlit as st
import requests
from io import BytesIO
from PIL import Image
import os
from datetime import datetime
import uuid
from dotenv import load_dotenv
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import time

load_dotenv(override=True)

# Page config
st.set_page_config(
    page_title="AI Video Generator",
    page_icon="🎬",
    layout="wide"
)

# MongoDB Configuration
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "children_drawing_animation")

def call_fastapi_endpoint(uploaded_file, user_prompt, resolution, duration):
    """Call FastAPI endpoint to generate video using multipart/form-data"""
    api_url = os.getenv("FASTAPI_URL", "http://localhost:8000") + "/generate-video"

    # Prepare multipart form data
    files = {
        "image_file": (uploaded_file.name, uploaded_file, uploaded_file.type)
    }
    data = {
        "user_prompt": user_prompt,
        "resolution": resolution,
        "duration": str(duration)
    }

    try:
        response = requests.post(api_url, files=files, data=data, timeout=300)

        if response.status_code == 400:
            detail = response.json().get("detail", "")
            if "NSFW content detected" in detail:
                st.warning("🚫 The uploaded image was detected as NSFW content and was found to be inappropriate. Please upload a different image.")
                return None

        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        st.error(f"API Error: {e}")
        return None

async def save_feedback_to_mongodb(video_s3_url, feedback, comment):
    """Save user feedback to MongoDB asynchronously"""
    try:
        client = AsyncIOMotorClient(MONGODB_URI)
        db = client[MONGO_DB_NAME]
        collection = db['video_gen']
        result = await collection.update_one(
            {"video_url": video_s3_url},
            {
                "$set": {
                    "feedback": feedback,
                    "comment": comment,
                    "feedback_timestamp": datetime.now()
                }
            }
        )
        return result.modified_count > 0
    except Exception as e:
        st.error(f"Error saving feedback: {e}")
        return False

# Main UI
st.title("🎬 AI Video Generator")
st.markdown("Upload an image and generate AI-powered videos")

# Sidebar for configuration
# with st.sidebar:
#     st.header("⚙️ Configuration")
    
#     # API endpoint
#     api_url = st.text_input(
#         "FastAPI Endpoint",
#         value=os.getenv("FASTAPI_URL", "http://localhost:8000"),
#         help="Your FastAPI server URL"
#     )
#     os.environ["FASTAPI_URL"] = api_url
    
#     # S3 configuration
#     st.subheader("S3 Configuration")
#     use_s3 = st.checkbox("Use S3 for storage", value=True)
    
#     if use_s3:
#         s3_bucket = st.text_input("S3 Bucket", value=S3_BUCKET)
#         os.environ["S3_BUCKET_NAME"] = s3_bucket

# Get config from environment
api_url = os.getenv("FASTAPI_URL", "http://localhost:8000")
S3_BUCKET = os.getenv("S3_BUCKET_NAME", "your-bucket-name")
use_s3 = True  # Always use S3 in this version
S3_IMAGE_FOLDER = os.getenv("S3_IMAGE_FOLDER", "Images_for_video_gen")
S3_VIDEO_FOLDER = os.getenv("S3_VIDEO_FOLDER", "Videos_SyngogTegn")

# Main content
col1, col2 = st.columns([1, 1])

with col1:
    st.header("📤 Upload & Configure")
    
    # Image upload
    uploaded_file = st.file_uploader(
        "Choose an image",
        type=['png', 'jpg', 'jpeg'],
        help="Upload the base image for video generation"
    )
    
    if uploaded_file:
        st.image(uploaded_file, caption="Uploaded Image", width='stretch')
        
        # Store image data
        if 'image_url' not in st.session_state:
            st.session_state.image_url = None
        if 'image_b64' not in st.session_state:
            st.session_state.image_b64 = None
    
    # Input parameters
    st.subheader("Video Parameters")
    
    user_prompt = st.text_area(
        "Prompt",
        placeholder="Describe the motion or scene you want...",
        help="Describe how you want the video to be generated",
        height=100
    )
    
    col_res, col_dur = st.columns(2)
    
    with col_res:
        resolution = st.selectbox(
            "Resolution",
            options=["480p", "720p", "1080p"],
            index=0
        )
    
    with col_dur:
        duration = st.number_input(
            "Duration (seconds)",
            min_value=5,
            max_value=7,
            value=5,
            step=1
        )
    
    # Generate button
    generate_btn = st.button("🎥 Generate Video", type="primary", width='stretch')

with col2:
    st.header("🎞️ Generated Video")
    
    if generate_btn:
        if not uploaded_file:
            st.warning("⚠️ Please upload an image first!")
        elif not user_prompt:
            st.warning("⚠️ Please enter a prompt!")
        else:
            with st.spinner("🔄 Processing..."):
                result = call_fastapi_endpoint(
                    uploaded_file=uploaded_file,
                    user_prompt=user_prompt,
                    resolution=resolution,
                    duration=duration
                )
                if result:
                    st.success("✅ Video generated successfully!")
                    st.session_state.video_result = result
                    
                    # Display video
                    if 'video_url' in result:
                        st.video(result['video_url'])
                        
                        # Download button
                        st.download_button(
                            label="⬇️ Download Video",
                            data=requests.get(result['video_url']).content,
                            file_name=f"generated_video_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4",
                            mime="video/mp4"
                        )
                        
                        # Display metadata
                        with st.expander("📊 Video Metadata"):
                            st.json(result)
                else:
                    st.error("❌ Failed to generate video")
    
    # Display previous result if exists
    elif 'video_result' in st.session_state:
        result = st.session_state.video_result
        if 'video_url' in result:
            st.video(result['video_url'])
            
            st.download_button(
                label="⬇️ Download Video",
                data=requests.get(result['video_url']).content,
                file_name=f"generated_video_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4",
                mime="video/mp4"
            )
            
            with st.expander("📊 Video Metadata"):
                st.json(result)
    else:
        st.info("👆 Upload an image and click 'Generate Video' to start")
    
    # Feedback Section
    if 'video_result' in st.session_state and 'video_url' in st.session_state.video_result:
        st.markdown("---")
        st.subheader("📝 Share Your Feedback")

        result = st.session_state.video_result
        video_s3_url = result.get('metadata', {}).get('video_url', '')

        # Store feedback in session state
        if 'feedback_value' not in st.session_state:
            st.session_state.feedback_value = None
        if 'feedback_comment' not in st.session_state:
            st.session_state.feedback_comment = ""

        col_like, col_dislike = st.columns(2)

        with col_like:
            if st.button("👍 Like", key="like_btn", use_container_width=True):
                st.session_state.feedback_value = "like"
        with col_dislike:
            if st.button("👎 Dislike", key="dislike_btn", use_container_width=True):
                st.session_state.feedback_value = "dislike"

        # Show which button is selected
        if st.session_state.feedback_value == "like":
            col_like.success("👍 Liked!")
        elif st.session_state.feedback_value == "dislike":
            col_dislike.error("👎 Disliked!")

        # Comment text area
        st.session_state.feedback_comment = st.text_area(
            "Comments (optional)",
            value=st.session_state.feedback_comment,
            placeholder="Share your thoughts or suggestions about the generated video...",
            height=80
        )

        # Submit feedback button
        submit_feedback_btn = st.button("✅ Submit Feedback", type="primary", use_container_width=True)

        # Handle feedback submission
        if submit_feedback_btn:
            feedback_value = st.session_state.get('feedback_value', None)
            feedback_comment = st.session_state.get('feedback_comment', "")
            if feedback_value:
                with st.spinner("Saving feedback..."):
                    success = asyncio.run(
                        save_feedback_to_mongodb(
                            video_s3_url=video_s3_url,
                            feedback=feedback_value,
                            comment=feedback_comment
                        )
                    )

                    if success:
                        st.success("✅ Thank you for your feedback!")
                        time.sleep(3)
                        st.session_state.feedback_value = None  # Reset after submission
                        st.session_state.feedback_comment = ""  # Reset comment
                        st.rerun()
                    else:
                        st.error("❌ Failed to save feedback. Please try again.")
            else:
                st.warning("⚠️ Please provide feedback (like/dislike) before submitting.")

