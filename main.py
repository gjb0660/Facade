import sys

from PySide6.QtCore import QObject, Slot
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle


class ApplicationContext(QObject):
    def __init__(self, engine: QQmlApplicationEngine) -> None:
        root = engine.rootObjects()[0]
        super().__init__(root)
        self._listen = False
        engine.rootContext().setContextProperty("pyObject", self)

    @Slot(result=str)
    def commit(self):
        return "Not Implemented"


def main():
    QQuickStyle.setStyle("Fusion")
    app = QGuiApplication(sys.argv)
    engine = QQmlApplicationEngine("qml/main.qml")
    if not engine.rootObjects():
        sys.exit(-1)
    ApplicationContext(engine)
    # QTimer.singleShot(6000, app.quit)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
