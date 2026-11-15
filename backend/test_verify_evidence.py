from pathlib import Path
from backend.gemini_api import verify_evidence

# Locate our test image
image_path = Path(__file__).parent / "test_photo.jpg"

# Read the image
with open(image_path, "rb") as image_file:
    image_bytes = image_file.read()

# Call the Gemini verification function
result = verify_evidence(
    task_name="Clean my desk",
    task_description="Remove clutter and organize the desk.",
    image_bytes=image_bytes,
    mime_type="image/jpeg"
)

# Display the result
print("Verification Result:", result.verified)
print("Reason:", result.reason)
