import numpy as np
import cv2
import requests


def main() -> None:
    # Create a simple synthetic grayscale image so the endpoint can be exercised
    img = np.full((256, 256, 3), 128, dtype=np.uint8)
    success, buffer = cv2.imencode(".png", img)
    if not success:
        print("Failed to encode synthetic image.")
        return

    img_bytes = buffer.tobytes()

    # Reuse the same synthetic image three times to satisfy the multi-view requirement.
    # This will not produce a meaningful facial analysis but is sufficient to validate
    # that the backend no longer raises a 500 error on multi-upload.
    files = [
        ("files", (f"test_{i}.png", img_bytes, "image/png"))
        for i in range(3)
    ]

    resp = requests.post("http://127.0.0.1:8000/analyze", files=files)
    print("Status:", resp.status_code)
    print("Body (first 500 chars):")
    print(resp.text[:500])


if __name__ == "__main__":
    main()

