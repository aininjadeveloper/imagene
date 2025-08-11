import os
from dotenv import load_dotenv

# Force load environment
load_dotenv(override=True)

# Set the critical environment variables
env_vars = {
    'SPACE_TEXT2IMG': 'black-forest-labs/FLUX.1-schnell',
    'SPACE_IMG2IMG': 'stabilityai/stable-diffusion-xl-base-1.0',
    'SPACE_INPAINT': 'Sanster/Lama-Cleaner',
    'SPACE_REMOVE_BG': 'schirrmacher/ormbg',
    'SPACE_UPSCALE': 'akhaliq/Real-ESRGAN',
    'SPACE_FACE': 'akhaliq/GFPGAN',
    'SPACE_UNBLUR': 'sczhou/Real-ESRGAN',
    'SPACE_3D': 'stabilityai/Stable-Diffusion-3D',
    'PUBLIC_BASE_URL': 'https://imagegene.replit.app'
}

for key, value in env_vars.items():
    os.environ[key] = value
    print(f"Set {key}: {value}")

print("Environment variables configured!")
