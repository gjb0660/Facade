import signal
import sys
import traceback

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle

from core.facedetector import detect_faces, get_detector, release


class ApplicationContext(QObject):
    def setDefault(self):
        self.paramsChanged.emit(get_detector().prarmeters)

    @Slot(QUrl, result=str)
    def toLocalFile(self, url: QUrl) -> str:
        return QUrl.toLocalFile(url)

    def getModel(self):
        return get_detector().model

    def setModel(self, url: str):
        print(f"server: Selected '{url}'")
        get_detector().model = url

    def getParams(self):
        return get_detector().prarmeters

    def setParams(self, params: dict):
        print(f"server: Parameters '{params}'")
        get_detector().prarmeters = params
        self.paramsChanged.emit(get_detector().prarmeters)

    paramsChanged = Signal(dict)
    model = Property(str, getModel, setModel)
    params = Property(dict, getParams, setParams, notify=paramsChanged)

    @Slot(str)
    def commit(self, url: str):
        print(f"server: Received '{url}'")
        try:
            detect_faces(url)
        except Exception as e:
            print(f"server: Error '{e}'")
            traceback.print_exc()


def main():
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    QQuickStyle.setStyle("Fusion")
    app = QGuiApplication(sys.argv)
    app.aboutToQuit.connect(release)
    context = ApplicationContext(app)

    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("appContext", context)
    engine.load("qml/main.qml")
    if not engine.rootObjects():
        sys.exit(-1)

    context.setDefault()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
