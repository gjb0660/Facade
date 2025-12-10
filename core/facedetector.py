from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field, replace
from typing import Callable, Literal, Optional, Sequence, TypedDict, get_type_hints
from urllib.parse import parse_qsl, urlparse

import cv2
import numpy as np


class CascadePreset(TypedDict, total=False):
    scaleFactor: float
    minNeighbors: int
    flags: int
    minSize: Optional[float]
    maxSize: Optional[float]


@dataclass(frozen=True)
class CascadeConfig:
    model: str = "haarcascade_frontalface_default"
    enabled: bool = True
    defaults: CascadePreset = field(default_factory=CascadePreset)


@dataclass(kw_only=True)
class CascadeParams:
    scaleFactor: float = 1.3
    minNeighbors: int = 5
    flags: int = cv2.CASCADE_DO_CANNY_PRUNING
    minSize: Optional[float] = None
    maxSize: Optional[float] = None


def _check_field_match():
    preset_fields = set(get_type_hints(CascadePreset).keys())
    params_fields = set(get_type_hints(CascadeParams).keys())

    if preset_fields != params_fields:
        missing_in_preset = params_fields - preset_fields
        missing_in_params = preset_fields - params_fields
        raise TypeError(
            "CascadePreset and CascadeParams fields mismatch:\n"
            f"  Missing in CascadePreset: {missing_in_preset or '{}'}\n"
            f"  Missing in CascadeParams: {missing_in_params or '{}'}"
        )


# Run check at import time
_check_field_match()


_MODEL_IDENTIFIER_RE = re.compile(r"^[a-zA-Z0-9_-]+(\.[a-zA-Z0-9_-]+)*$")


class Globals:
    # 静态配置
    class Config:
        defaults: CascadePreset = {
            "scaleFactor": 1.3,
            "minNeighbors": 5,
            "flags": cv2.CASCADE_DO_CANNY_PRUNING,
        }
        cascades: dict[str, CascadeConfig] = {
            "face.frontalface": CascadeConfig(
                model="haarcascade_frontalface_default",
                defaults={"scaleFactor": 1.3, "minNeighbors": 5},
            ),
            "face.profileface": CascadeConfig(
                model="haarcascade_profileface",
                enabled=False,
                defaults={},
            ),
            "eye.glasses": CascadeConfig(
                model="haarcascade_eye_tree_eyeglasses",
                defaults={"scaleFactor": 1.1, "minNeighbors": 3, "minSize": 0.2},
            ),
            "mouth.smile": CascadeConfig(
                model="haarcascade_smile",
                enabled=False,
                defaults={},
            ),
        }

    # 动态参数
    class Params:
        # base params
        mode: Literal["simple", "cascades"] = "simple"

        # simple mode
        primary: Literal["face", "eye", "mouth"] = "face"

        # cascades mode
        cascades: dict[str, CascadeParams] = {}

    @staticmethod
    def getPreset(name: str) -> CascadeConfig:
        if name not in Globals.Config.cascades:
            available = ", ".join(Globals.Config.cascades.keys())
            raise KeyError(f"Unknown cascade preset: {name}. Available: [{available}]")

        return replace(
            Globals.Config.cascades[name],
            defaults={
                **Globals.Config.defaults,
                **Globals.Config.cascades[name].defaults,
            },
        )

    @staticmethod
    def createConfig(
        model: str, overrides: Optional[CascadePreset] = None
    ) -> CascadeConfig:
        # 安全检查，避免路径攻击
        if not _MODEL_IDENTIFIER_RE.match(model):
            raise ValueError(f"Invalid model: '{model}'.")

        if overrides is None:
            overrides = {}

        return CascadeConfig(
            model=model,
            enabled=True,
            defaults={
                **Globals.Config.defaults,
                **overrides,
            },
        )

    @staticmethod
    def getParams(name: str, config: Optional[CascadeConfig] = None) -> CascadeParams:
        if name in Globals.Params.cascades:
            return Globals.Params.cascades[name]

        if config is None:
            params = CascadeParams()
        else:
            params = CascadeParams(**config.defaults)

        Globals.Params.cascades[name] = params
        return params

    @staticmethod
    def buildArgs(w: int, h: int, params: CascadeParams):
        args = {
            "scaleFactor": params.scaleFactor,
            "minNeighbors": params.minNeighbors,
            "flags": params.flags,
        }
        if params.minSize is not None:
            args["minSize"] = (int(w * params.minSize), int(h * params.minSize))
        if params.maxSize is not None:
            args["maxSize"] = (int(w * params.maxSize), int(h * params.maxSize))
        return args


class Detector:
    _model: str
    _cascade: cv2.CascadeClassifier
    _parameters: CascadeParams

    def __init__(self, model: str, params: CascadeParams):
        self._model = model
        self._cascade = cv2.CascadeClassifier(f"models/haarcascades/{self._model}.xml")
        self._parameters = params

    @property
    def model(self):
        return self._model

    @model.setter
    def model(self, model: str):
        if self._model == model:
            return

        self._model = model
        self._cascade = cv2.CascadeClassifier(f"models/haarcascades/{self._model}.xml")

    @property
    def cascade(self):
        return self._cascade

    @property
    def parameters(self) -> dict[str, object]:
        return asdict(self._parameters)

    @parameters.setter
    def parameters(self, params: dict[str, object]):
        for key, value in params.items():
            if key.startswith("_"):
                print(f"server: Error 'cannot set private parameter '{key}'")
                continue
            if not hasattr(self._parameters, key):
                print(f"server: Error 'got an unexpected keyword parameter '{key}'")
                continue
            setattr(self._parameters, key, value)

    def detect(self, img: cv2.typing.MatLike) -> Sequence[cv2.typing.Rect]:
        # 使用 OpenCV 进行检测
        args = Globals.buildArgs(img.shape[1], img.shape[0], self._parameters)
        return self._cascade.detectMultiScale(img, **args)


def loadDetector(name: str) -> Detector:
    config = Globals.getPreset(name)
    params = Globals.getParams(name, config)
    return Detector(config.model, params)


def createDetector(
    name: str,
    *,
    model: str,
    overrides: Optional[CascadePreset] = None,
) -> Detector:
    config = Globals.createConfig(model, overrides)
    params = Globals.getParams(name, config)
    return Detector(config.model, params)


@dataclass
class BaseObject:
    x: int
    y: int
    w: int
    h: int

    @property
    def rect(self) -> tuple[int, int, int, int]:
        return (self.x, self.y, self.w, self.h)

    def of(self, img: cv2.typing.MatLike) -> cv2.typing.MatLike:
        return img[self.y : self.y + self.h, self.x : self.x + self.w]


@dataclass(kw_only=True)
class EyeObject(BaseObject):
    pose: Literal["unknown", "left", "right"] = "unknown"


@dataclass(kw_only=True)
class MouthObject(BaseObject):
    pose: Literal["smile"] = "smile"


@dataclass(kw_only=True)
class FaceObject(BaseObject):
    pose: Literal["frontalface", "profileface"] = "frontalface"

    # 子节点
    eyes: list[EyeObject] = field(default_factory=list)
    mouths: list[MouthObject] = field(default_factory=list)


@dataclass
class DetectResult:
    faces: list[FaceObject]

    # 图像元数据
    width: int
    height: int
    source: Optional[str] = None  # 文件路径 或 camera://0 等


def doSimpleDetect(img: cv2.typing.MatLike) -> DetectResult:
    faces = faceDetector.detect(img)
    return DetectResult(
        [FaceObject(x, y, w, h) for x, y, w, h in faces],
        img.shape[1],
        img.shape[0],
    )


def doCascadeDetect(img: cv2.typing.MatLike) -> DetectResult:
    faces = faceDetector.detect(img)
    result = DetectResult(
        [FaceObject(x, y, w, h) for x, y, w, h in faces],
        img.shape[1],
        img.shape[0],
    )

    for face in result.faces:
        eyes = eyeDetector.detect(face.of(img))
        face.eyes = [EyeObject(ex, ey, ew, eh) for ex, ey, ew, eh in eyes]
    return result


@dataclass(frozen=True)
class RenderConfig:
    color: tuple[int, int, int] = (255, 255, 0)  # (B, G, R)
    thickness: int = 2


class Renderer:
    renders: dict[str, RenderConfig] = {
        "face": RenderConfig(
            color=(255, 255, 0),
            thickness=2,
        ),
        "eye": RenderConfig(
            color=(0, 255, 255),
            thickness=2,
        ),
        "mouth": RenderConfig(
            color=(255, 0, 255),
            thickness=2,
        ),
    }
    fallback = RenderConfig()

    @staticmethod
    def drawRect(
        cfg: str,
        img: cv2.typing.MatLike,
        obj: BaseObject,
        ref: Optional[BaseObject] = None,
    ) -> None:
        ox, oy = (0, 0) if ref is None else (ref.x, ref.y)
        rc = Renderer.renders.get(cfg, Renderer.fallback)
        cv2.rectangle(
            img,
            (ox + obj.x, oy + obj.y),
            (ox + obj.x + obj.w, oy + obj.y + obj.h),
            rc.color,
            rc.thickness,
        )

    @staticmethod
    def render(img: cv2.typing.MatLike, result: DetectResult):
        for face in result.faces:
            Renderer.drawRect("face", img, face)

            for eye in face.eyes:
                Renderer.drawRect("eye", img, eye, face)

            for mouth in face.mouths:
                Renderer.drawRect("mouth", img, mouth, face)

        return img


class CameraX:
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


camera = CameraX()

# 预定义检测器
faceDetector = loadDetector("face.frontalface")
eyeDetector = loadDetector("eye.glasses")


def destroyAllDetector():
    global faceDetector, eyeDetector
    del faceDetector
    del eyeDetector


def getDetector(type: str) -> Detector:
    mapping = {
        "face": faceDetector,
        "eye": eyeDetector,
    }
    return mapping.get(type, faceDetector)


def release():
    camera.activate(-1)
    cv2.destroyAllWindows()
    destroyAllDetector()


def get_detector() -> Detector:
    return getDetector(Globals.Params.primary)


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
    result = doCascadeDetect(gray)

    for i, face in enumerate(result.faces):
        x, y, w, h = face.x, face.y, face.w, face.h
        print(f"faces detected: [{i + 1}] {x=}, {y=}, {w=}, {h=}")

        for j, eye in enumerate(face.eyes):
            ex, ey, ew, eh = eye.x, eye.y, eye.w, eye.h
            print(f"faces detected: [{i + 1}][{j + 1}] {ex=}, {ey=}, {ew=}, {eh=}")

    Renderer.render(img, result)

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
        result = doCascadeDetect(gray)

        Renderer.render(frame, result)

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
