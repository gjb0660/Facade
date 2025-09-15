import signal
import sys

from PySide6.QtCore import QObject, QUrl, Slot
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle

from core.facedetector import detect_faces


class ApplicationContext(QObject):
    def __init__(self, engine: QQmlApplicationEngine) -> None:
        super().__init__(engine.rootObjects()[0])
        engine.rootContext().setContextProperty("appContext", self)

    @Slot(QUrl, result=str)
    def toLocalFile(self, url: QUrl) -> str:
        return QUrl.toLocalFile(url)

    @Slot(str)
    def commit(self, url: str):
        print(f"server: Received '{url}'")
        try:
            detect_faces(url)
        except Exception as e:
            print(f"server: Error '{e}'")


def main():
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    QQuickStyle.setStyle("Fusion")
    app = QGuiApplication(sys.argv)
    engine = QQmlApplicationEngine("qml/main.qml")
    if not engine.rootObjects():
        sys.exit(-1)
    ApplicationContext(engine)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
