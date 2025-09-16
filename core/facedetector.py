from typing import TypedDict

import cv2
import numpy as np


class FaceDetector:
    class Params(TypedDict):
        scaleFactor: float
        minNeighbors: int

    _model: str
    _face_cascade: cv2.CascadeClassifier
    _parameters: Params

    def __init__(self):
        self._model = "haarcascade_frontalface_default"
        self._face_cascade = cv2.CascadeClassifier(
            f"models/haarcascades/{self._model}.xml"
        )
        self._parameters = FaceDetector.Params(
            scaleFactor=1.1,
            minNeighbors=3,
        )

    @property
    def model(self):
        return self._model

    @model.setter
    def model(self, model: str):
        if self._model == model:
            return

        self._model = model
        self._face_cascade = cv2.CascadeClassifier(f"models/haarcascades/{model}.xml")

    @property
    def face_cascade(self):
        return self._face_cascade

    @property
    def prarmeters(self) -> Params:
        return self._parameters

    @prarmeters.setter
    def prarmeters(self, params: dict):
        for key, value in params.items():
            if key not in self._parameters:
                print(f"server: Error 'got an unexpected keyword parameter '{key}'")
                continue
            self._parameters[key] = value

    def detect(self, img: cv2.typing.MatLike):
        scaleFactor = self._parameters["scaleFactor"]
        minNeighbors = self._parameters["minNeighbors"]
        faces = self._face_cascade.detectMultiScale(
            img,
            scaleFactor,
            minNeighbors,
            flags=cv2.CASCADE_DO_CANNY_PRUNING,
        )
        return faces


detector = FaceDetector()


def release():
    cv2.destroyAllWindows()
    global detector
    del detector


def get_detector() -> FaceDetector:
    return detector


def _resize_image_to_suitable(
    img: cv2.typing.MatLike, implicit_width=1080, implicit_height=960
):
    h, w = img.shape[:2]
    if w > h:
        if implicit_width > w:
            return img
        ratio = implicit_width / float(w)
        height = int(h * ratio)
        width = implicit_width
    else:
        if implicit_height > h:
            return img
        ratio = implicit_height / float(h)
        width = int(w * ratio)
        height = implicit_height
    return cv2.resize(img, (width, height))


def open_image(file: str):
    img = cv2.imdecode(np.fromfile(file, dtype=np.uint8), cv2.IMREAD_COLOR)
    img = _resize_image_to_suitable(img)
    return img


def detect_faces(img: str | cv2.typing.MatLike):
    if isinstance(img, str):
        img = open_image(img)

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    faces = detector.detect(gray)

    for i, face in enumerate(faces):
        x, y, w, h = face
        cv2.rectangle(img, (x, y), (x + w, y + h), (255, 255, 0), 2)
        print(f"faces detected: [{i + 1}] {x=}, {y=}, {w=}, {h=}")

    cv2.namedWindow("faces", cv2.WINDOW_AUTOSIZE)
    cv2.imshow("faces", img)
