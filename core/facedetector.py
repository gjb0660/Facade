from typing import Callable, TypedDict
from urllib.parse import parse_qsl, urlparse

import cv2
import numpy as np


class EyesDetector:
    _eye_cascade: cv2.CascadeClassifier
    _eyeglasses_cascade: cv2.CascadeClassifier
    _lefteye_cascade: cv2.CascadeClassifier
    _righteye_cascade: cv2.CascadeClassifier
    scaleFactor: float
    minNeighbors: int

    def __init__(self):
        self._eye_cascade = cv2.CascadeClassifier(
            "models/haarcascades/haarcascade_eye.xml"
        )
        self._eyeglasses_cascade = cv2.CascadeClassifier(
            "models/haarcascades/haarcascade_eye_tree_eyeglasses.xml"
        )
        self._lefteye_cascade = cv2.CascadeClassifier(
            "models/haarcascades/haarcascade_lefteye_2splits.xml"
        )
        self._righteye_cascade = cv2.CascadeClassifier(
            "models/haarcascades/haarcascade_righteye_2splits.xml"
        )
        self.scaleFactor = 1.1
        self.minNeighbors = 3

    @property
    def prarmeters(self) -> dict:
        return {
            "scaleFactor": self.scaleFactor,
            "minNeighbors": self.minNeighbors,
        }

    @prarmeters.setter
    def prarmeters(self, params: dict):
        if params.get("scaleFactor"):
            self.scaleFactor = params["scaleFactor"]
        if params.get("minNeighbors"):
            self.minNeighbors = params["minNeighbors"]

    def detect(self, img: cv2.typing.MatLike):
        h, w = img.shape[:2]
        eyes = self._eye_cascade.detectMultiScale(
            img,
            self.scaleFactor,
            self.minNeighbors,
            flags=cv2.CASCADE_DO_CANNY_PRUNING,
            minSize=(int(w / 5), int(h / 5)),
        )
        return eyes

    def detect_glasses(self, img: cv2.typing.MatLike):
        h, w = img.shape[:2]
        eyeglasses = self._eyeglasses_cascade.detectMultiScale(
            img,
            self.scaleFactor,
            self.minNeighbors,
            flags=cv2.CASCADE_DO_CANNY_PRUNING,
            minSize=(int(w / 5), int(h / 5)),
        )
        return eyeglasses

    def detect_2splits(self, img: cv2.typing.MatLike):
        h, w = img.shape[:2]
        lefteye = self._lefteye_cascade.detectMultiScale(
            img,
            self.scaleFactor,
            self.minNeighbors,
            flags=cv2.CASCADE_DO_CANNY_PRUNING,
            minSize=(int(w / 5), int(h / 5)),
        )
        righteye = self._righteye_cascade.detectMultiScale(
            img,
            self.scaleFactor,
            self.minNeighbors,
            flags=cv2.CASCADE_DO_CANNY_PRUNING,
            minSize=(int(w / 5), int(h / 5)),
        )
        return lefteye, righteye


class FaceDetector:
    class Params(TypedDict):
        scaleFactor: float
        minNeighbors: int

    _model: str
    _face_cascade: cv2.CascadeClassifier
    _parameters: Params
    eyes: EyesDetector

    def __init__(self):
        self._model = "haarcascade_frontalface_default"
        self._face_cascade = cv2.CascadeClassifier(
            f"models/haarcascades/{self._model}.xml"
        )
        self._parameters = FaceDetector.Params(
            scaleFactor=1.3,
            minNeighbors=5,
        )
        self.eyes = EyesDetector()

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


class CameraManager:
    _index: int
    _capture: cv2.VideoCapture
    _worker: Callable[[cv2.typing.MatLike], bool]

    def __init__(self):
        self._index = -1
        self._capture = None
        self._worker = None

    def activate(self, index: int):
        if self._index == index:
            return

        if self._capture is not None:
            self._capture.release()
            self._index = -1
            self._capture = None
            self._worker = None

        if index < 0:
            return

        cap = cv2.VideoCapture(index)
        if not cap.isOpened():
            raise IOError("server: Error opening video stream or file")
        self._index = index
        self._capture = cap

    def is_alive(self, index=-1) -> bool:
        if index < 0:
            return self._index >= 0
        return self._index == index

    def get_active(self) -> cv2.VideoCapture:
        assert self._capture is not None, "server: No active capture"
        return self._capture

    def set_size(self, width: int, height: int):
        assert self._capture is not None, "server: No active capture"
        self._capture.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self._capture.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

    def dump(self):
        cap = self.get_active()
        print("server: ==== CAPTURE PROPERTIES  ====")
        print(f"server:  FRAME_WIDTH    = {cap.get(cv2.CAP_PROP_FRAME_WIDTH)}")
        print(f"server:  FRAME_HEIGHT   = {cap.get(cv2.CAP_PROP_FRAME_HEIGHT)}")
        print(f"server:  FPS            = {cap.get(cv2.CAP_PROP_FPS)}")
        print(f"server:  FOURCC         = {cap.get(cv2.CAP_PROP_FOURCC)}")
        print(f"server:  FRAME_COUNT    = {cap.get(cv2.CAP_PROP_FRAME_COUNT)}")
        print("server: ============================")

    def process(self, worker: Callable[[cv2.typing.MatLike], bool]):
        cap = self.get_active()
        self._worker = worker
        while self._worker is worker:
            ret, frame = cap.read()
            if not ret:
                break
            frame = cv2.flip(frame, 1)  # 左右翻转
            if not worker(frame):
                break
        self._worker = None


detector = FaceDetector()
camera = CameraManager()


def release():
    camera.activate(-1)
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


def detect_faces_in_image(img: str | cv2.typing.MatLike):
    if isinstance(img, str):
        img = open_image(img)

    camera.activate(-1)  # 关闭摄像头

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    faces = detector.detect(gray)

    for i, face in enumerate(faces):
        x, y, w, h = face
        cv2.rectangle(img, (x, y), (x + w, y + h), (255, 255, 0), 2)
        print(f"faces detected: [{i + 1}] {x=}, {y=}, {w=}, {h=}")

        if not hasattr(detector, "eyes"):
            continue

        eyes = detector.eyes.detect_glasses(gray[y : y + h, x : x + w])

        for j, eye in enumerate(eyes):
            ex, ey, ew, eh = eye
            cv2.rectangle(
                img,
                (x + ex, y + ey),
                (x + ex + ew, y + ey + eh),
                (0, 255, 255),
                2,
            )
            print(f"faces detected: [{i + 1}][{j + 1}] {ex=}, {ey=}, {ew=}, {eh=}")

    cv2.namedWindow("faces", cv2.WINDOW_AUTOSIZE)
    cv2.imshow("faces", img)


def detect_faces_in_video(index: int):
    if camera.is_alive(index):
        return

    camera.activate(index)
    camera.set_size(1280, 720)
    camera.dump()

    cv2.namedWindow("faces", cv2.WINDOW_AUTOSIZE)

    def detect_frame(frame: cv2.typing.MatLike):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = detector.detect(gray)

        for x, y, w, h in faces:
            cv2.rectangle(frame, (x, y), (x + w, y + h), (255, 255, 0), 2)

            if not hasattr(detector, "eyes"):
                continue

            eyes = detector.eyes.detect_glasses(gray[y : y + h, x : x + w])
            for ex, ey, ew, eh in eyes:
                cv2.rectangle(
                    frame,
                    (x + ex, y + ey),
                    (x + ex + ew, y + ey + eh),
                    (0, 255, 255),
                    2,
                )

        cv2.imshow("faces", frame)
        if cv2.waitKey(5) > 0:
            cv2.destroyWindow("faces")
            return False
        return True

    print(f"faces detected: video {index} start")
    camera.process(detect_frame)
    print(f"faces detected: video {index} stop!")
    camera.activate(-1)  # 关闭摄像头


def parse_query(qs: str) -> dict[str, bool | int | str]:
    result = {}
    for key, value in parse_qsl(qs, keep_blank_values=True):
        if value == "":
            result[key] = True
        elif value[0].isdigit() or (value[0] == "-" and value[1].isdigit()):
            result[key] = int(value)
        else:
            result[key] = value
    return result


def detect_faces_in_url(url: str):
    parsed_url = urlparse(url)
    print("server: urlparse:", parsed_url)

    if parsed_url.scheme == "file":
        if parsed_url.netloc:
            file = "//" + parsed_url.netloc + parsed_url.path
        elif (
            len(parsed_url.path) > 2
            and parsed_url.path[0] == "/"
            and parsed_url.path[2] == ":"
        ):
            file = parsed_url.path[1:]
        else:
            file = parsed_url.path
        detect_faces_in_image(file)
        return

    if parsed_url.scheme == "camera":
        detect_faces_in_video(int(parsed_url.netloc))
        return

    raise TypeError("server: Supported only files and video stream")


def detect_faces(path_or_url: str):
    # 设备编号
    if path_or_url.isdigit():
        detect_faces_in_video(int(path_or_url))

    # UNC 路径 (网络共享)
    elif path_or_url.startswith("//"):
        detect_faces_in_image(path_or_url)

    # Windows 盘符路径
    elif len(path_or_url) > 1 and path_or_url[1] == ":":
        detect_faces_in_image(path_or_url)

    else:
        return detect_faces_in_url(path_or_url)
