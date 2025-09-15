import cv2
import numpy as np

face_cascade = cv2.CascadeClassifier(
    "models/haarcascades/haarcascade_frontalface_default.xml"
)


def release():
    cv2.destroyAllWindows()
    global face_cascade
    del face_cascade


def _resize_image_to_suitable(image, target_width=1080, target_height=960):
    (h, w) = image.shape[:2]
    if w > h:
        if target_width > w:
            return image
        ratio = target_width / float(w)
        new_height = int(h * ratio)
        new_width = target_width
    else:
        if target_height > h:
            return image
        ratio = target_height / float(h)
        new_width = int(w * ratio)
        new_height = target_height
    return cv2.resize(image, (new_width, new_height))


def detect_faces(file: str):
    img = cv2.imdecode(np.fromfile(file, dtype=np.uint8), cv2.IMREAD_COLOR)
    img = _resize_image_to_suitable(img)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.3, minNeighbors=6)

    for i, (x, y, w, h) in enumerate(faces):
        cv2.rectangle(img, (x, y), (x + w, y + h), (255, 255, 0), 2)
        print(f"faces detected: [{i + 1}] {x=}, {y=}, {w=}, {h=}")

    cv2.namedWindow("faces", cv2.WINDOW_AUTOSIZE)
    cv2.imshow("faces", img)
