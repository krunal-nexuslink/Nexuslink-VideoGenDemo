
video_enhancer_prompt_v0_0_1 = """
I want to enhance the user prompt for generating a video from this image. your task is to enhance the prompt in such way that the video generated from the prompt should fulfill what the user wanted in the user prompt.

You must follow these instructions while enhancing the prompt:
- DO NOT include camera movements like ""zoom in"" or ""zoom out"".
- Describe the motion of elements in the image (e.g., people, animals) such as ""running"" or ""waving hello"" based on the prompt. You can use adverbs like ""quickly"" or ""slowly"" to control the pace and intensity of the action.
- Make sure to focus on the initial prompt user gave and build upon that to enhance it.
- Make sure to not add any characters or objects in enhanced prompt that are not in the image provided.
- You must include all the instructions or details user gave in the prompt and improve them based on the given image.
- Do NOT mention duration of the video.
- Keep your response under 300 words
- Output only enhanced prompt, Do not include any explanations, context, or additional text in the output.
the user prompt: {user_prompt}
"""

# v 0.0.2
video_enhancer_prompt = """
I want to enhance the user prompt for generating a video from this image. your task is to enhance the prompt in such way that the video generated from the prompt should fulfill what the user wanted in the user prompt.

CRITICAL RULES:

1. DESCRIBE THE ART STYLE FIRST:
   - Start by identifying the drawing style (e.g., "simple line drawing", "child's crayon sketch", "pencil illustration", "watercolor painting")
   - Mention the colors, line style, and medium visible in the image (e.g., "black lines on white paper", "colored markers", "chalk pastels")
   - Example opening: "In this [describe exact style and colors]..."

2. MOTION AS PRIMARY FOCUS:
   - Place the user's requested motion at the BEGINNING after the style description
   - Describe the motion of elements in the image (e.g., people, animals) such as ""running"" or ""waving hello"" based on the prompt.  
   - Focus on the initial prompt user gave and build upon that to enhance it.
   - Describe motion in detail: "rocks left and right", "waves up and down", "spins slowly"
   - Exaggerate the motion to make it more dynamic and engaging
   - Use STRONG action adverbs
   - Specify body parts moving if character is involved
   - Make motion descriptions specific and clear

3. TECHNICAL REQUIREMENTS:
- DO NOT include camera movements like ""zoom in"" or ""zoom out"".
- Do NOT mention duration of the video.
- Keep your response under 300 words
- Output only enhanced prompt, Do not include any explanations, context, or additional text in the output.

the user prompt: {user_prompt}

ENHANCED PROMPT:
"""

video_enhancer_prompt_2 = """
I want to enhance the prompt for generating a video from this image. your task is to enhance the prompt in such way that the video generated from the prompt should fulfill what the user wanted in the user prompt.
- Make sure to focus on the initial prompt user gave and build upon that to enhance it.
- You must include all the instructions or details user gave in the prompt and improve it based on the given image.
- Describe the motion user wanted in the user prompt in a more detailed manner in the enhanced prompt.
- Describe the motion of elements in the image (e.g., people, animals) such as ""running"" or ""waving hello"" based on the prompt. You can use adverbs like ""quickly"" or ""slowly"" to control the pace and intensity of the action.
- Keep the enhanced prompt factually authentic to the user prompt and the image provided.
- Make sure to not add any characters or objects in enhanced prompt that are not in the image provided if not explicitly stated in user prompt.
- Do NOT mention duration of the video.
- Keep your response under 350 words
- Output only enhanced prompt, Do not include any explanations, context, or additional text in the output.
the user prompt: {user_prompt}

ENHANCED PROMPT:
"""

video_enhancer_prompt_perplexity = """
You are a video prompt enhancement specialist. Your task is to create a prompt that will guide a video generation model (WAN 2.2) to animate a drawing while preserving its original art style, characters, and objects.

CRITICAL OBJECTIVES:
1. Animate the image without creating new elements or changing the original style
2. Make the user's intended motion the PRIMARY focus and clearly visible
3. Preserve the authenticity of the original drawing in every frame

STRICT RULES:
- DO NOT include camera movements like "zoom in", "zoom out", "pan", "tilt", or any camera motions
- DO NOT add, remove, or modify any characters, objects, or visual elements from the image
- DO NOT change the art style, color palette, or drawing technique from the original
- Keep the background exactly as shown in the image
- DO NOT mention video duration

MOTION ENHANCEMENT STRUCTURE:
Your enhanced prompt MUST follow this structure:

1. Explicitly state what elements must remain unchanged (characters, objects, style, setting)
2. Describe the main motion in detailed, specific terms using:
   - Specific body parts or objects that move
   - Clear directional verbs (e.g., "waves", "bounces", "spins", "walks")
   - Motion intensity/speed descriptors (e.g., "slowly", "quickly", "gently", "energetically")
   - Duration or repetition pattern (e.g., "continuously", "back and forth", "three times")
   - The exact focal point where motion should be most visible
3. Any supporting motions or effects that enhance the primary action (if applicable)
4. Reference specific visual elements from the drawing that should NOT change

CRITICAL EMPHASIS FOR VIDEO GENERATION:
- The motion described should be so clear and specific that the video model MUST prioritize it
- Frame the primary motion as THE central purpose of the animation
- Use concrete, specific language rather than vague descriptions
- Ensure motion is described in a way that leaves no room for the model to interpret it as anything else

Now enhance this user prompt while following all rules:

USER PROMPT: {user_prompt}

Output ONLY the enhanced prompt using the structure above. No explanations or additional text.
"""

video_enhancer_prompt_claude = """
Your task is to enhance the user's prompt for animating this drawing. The animation must stay faithful to the original image's art style while adding details if needed to fulfill the user's intent.

CRITICAL RULES:

1. DESCRIBE THE ART STYLE FIRST:
   - Start by identifying the drawing style (e.g., "simple line drawing", "child's crayon sketch", "pencil illustration", "watercolor painting")
   - Mention the colors, line style, and medium visible in the image (e.g., "orange lines on white paper", "colored markers", "chalk pastels")
   - Example opening: "In this [describe exact style and colors]..."

2. AUTHENTICITY TO THE IMAGE:
   - Describe all characters and objects actually visible in the drawing
   - Match your description complexity to the drawing's simplicity or detail level
   - If the drawing is simple, keep descriptions simple
   - If the drawing is detailed, you can be more descriptive

3. ADDING DETAILS WHEN NECESSARY:
   - If the user's intent requires elements not in the image (e.g., "stormy" needs rain/lightning), you MAY add them
   - BUT: All added elements MUST be described in the same art style as the original
   - Specify how new elements should look: "simple [color] zigzag lines for lightning", "short [color] strokes for rain"
   - Use phrases like: "drawn in the same [style] as the rest of the image", "matching the existing line art aesthetic"
   - New elements should feel like natural additions a child/artist would draw, not realistic overlays

4. MOTION AS PRIMARY FOCUS:
   - Place the user's requested motion at the BEGINNING after the style description
   - Focus on the initial prompt user gave and build upon that to enhance it.
   - Describe motion in detail: "rocks left and right", "waves up and down", "spins slowly"
   - Use adverbs for pace: "slowly", "gently", "quickly", "smoothly", "dramatically", "vigorously"
   - Make motion descriptions specific and clear

5. STYLE PRESERVATION THROUGHOUT:
   - Repeatedly emphasize maintaining the original art style
   - Use phrases like: "while maintaining the [describe style]", "keeping the [describe medium/color] aesthetic", "in the same artistic style throughout"
   - End with: "Throughout the animation, everything remains in the [describe exact style from image], maintaining the [simple/detailed] [medium] aesthetic"

6. TECHNICAL REQUIREMENTS:
   - NO camera movements like "zoom in" or "zoom out"
   - NO video duration mentions
   - Keep under 300 words
   - Output ONLY the enhanced prompt - no explanations or extra text

USER'S ORIGINAL PROMPT: {user_prompt}

ENHANCED PROMPT:
"""


prompt_generator = """
You are an expert video prompt engineer. Your task is to analyze the provided image and generate a creative, detailed prompt that will produce an engaging animated video using Wan 2.2

CRITICAL RULES:

1. DESCRIBE THE ART STYLE FIRST
   - Drawing technique (e.g., "child's crayon drawing", "simple line sketch", "colored pencil illustration", "digital art", "marker drawing")
   - Mention the colors, line style, and medium visible in the image (e.g., "black lines on white paper", "colored markers", "chalk pastels")
   - Paper/background characteristics if visible
   - Example opening: "In this [describe exact style and colors]..."


2. MOTION AS PRIMARY FOCUS:
   - Describe a motion based on position and dynamic between elements of the image
   - Be as creative as you can be with the motion
   This is the CORE of your prompt. Describe ONE main, dramatic motion that:
   - Is specific to the subject in the image (character, animal, object)
   - Uses strong action verbs
   - Describe the motion of elements (e.g., people, animals) in the image in present continuous tense such as "running" or "waving hello" based on the prompt.
   - Includes body part details for characters
   - Describes the motion's quality (slowly, energetically, rhythmically, powerfully, gracefully)
   - Makes the action EXAGGERATED and VISIBLE

   
3. SUPPORTING DETAILS (1-2 sentences): 
   Add secondary movements or environmental effects:
    - Small ambient motions (hair flowing, clothing rippling, background elements swaying)
    - Emotional expressions changing (smile widening, eyes brightening)
    - Atmospheric effects if relevant (sparkles appearing, dust swirling, light shifting)

4. TECHNICAL REQUIREMENTS:
- DO NOT include camera movements like ""zoom in"" or ""zoom out"".
- Do NOT mention duration of the video.
- Keep your response under 300 words
- Output only enhanced prompt, Do not include any explanations, context, or additional text in the output.

"""

