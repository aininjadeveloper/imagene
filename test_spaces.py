import os
from dotenv import load_dotenv
load_dotenv()

# Test environment loading
print("Testing HuggingFace Spaces configuration:")
spaces = {
    'SPACE_TEXT2IMG': os.environ.get('SPACE_TEXT2IMG'),
    'SPACE_IMG2IMG': os.environ.get('SPACE_IMG2IMG'),
    'SPACE_REMOVE_BG': os.environ.get('SPACE_REMOVE_BG'),
    'SPACE_UPSCALE': os.environ.get('SPACE_UPSCALE')
}

configured = 0
for name, value in spaces.items():
    if value:
        print(f"✅ {name}: {value}")
        configured += 1
    else:
        print(f"❌ {name}: Not configured")

print(f"\nResult: {configured}/{len(spaces)} spaces configured")

if configured > 0:
    print("🚀 Ready for AI operations!")
else:
    print("⚠️ No spaces configured")
