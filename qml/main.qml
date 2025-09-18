import QtQuick
import QtQuick.Window
import QtQuick.Controls
import QtQuick.Dialogs
import Qt.labs.folderlistmodel

// qmllint disable unqualified

Window {
    id: root

    width: 360
    height: 120
    visible: true
    title: qsTr("Hello World")

    FolderListModel {
        id: folderModel
        folder: Qt.resolvedUrl("../models/haarcascades", root)
        nameFilters: ["*.xml"]
        showDirs: false

        onStatusChanged: {
            // console.log("folderModel status changed: " + status);
            if (status === FolderListModel.Ready) {
                inputModels.setDefaultFile("haarcascade_frontalface_default");
            }
        }
        function humanReadable(text: string): string {
            return text.replace("haarcascade_frontalface_", qsTr("级联分类器:正脸:"));
        }
    }

    FileDialog {
        id: fileDialog
        title: qsTr("选择文件")
        nameFilters: ["Image files (*.png *.jpg *.bmp)", "All files (*)"]
        onAccepted: {
            inputFiles.text = appContext.toLocalFile(selectedFile);
            inputFiles.accepted();
        }
    }

    Connections {
        target: appContext
        function onParamsChanged(params) {
            console.log("params changed: " + JSON.stringify(params));
            inputScaleFactor.value = params.scaleFactor * inputScaleFactor.factor;
            inputMinNeighbors.value = params.minNeighbors;
            if (inputFiles.text)
                inputFiles.accepted();
        }
    }

    Column {
        anchors.centerIn: parent
        spacing: 10

        Row {
            spacing: 10

            ComboBox {
                id: inputModels
                implicitWidth: root.width - 160
                model: folderModel
                displayText: folderModel.humanReadable(currentText)
                textRole: "fileBaseName"

                onActivated: appContext.model = currentText

                function setDefaultFile(file: string) {
                    currentIndex = inputModels.find(file);
                }
            }
            SpinBox {
                id: inputScaleFactor
                implicitWidth: 50
                from: 1.1 * factor
                to: 3.0 * factor
                stepSize: 0.1 * factor
                editable: true

                readonly property int factor: 100

                validator: DoubleValidator {
                    bottom: 1.0
                    top: 3.0
                    decimals: 2
                    notation: DoubleValidator.StandardNotation
                }
                textFromValue: function (value, locale) {
                    return Number(value / factor).toLocaleString(locale, "f", 2);
                }
                valueFromText: function (text, locale) {
                    return Math.round(Number.fromLocaleString(locale, text) * factor);
                }

                onValueModified: appContext.params = {
                    "scaleFactor": value / factor
                }
                ToolTip.visible: hovered
                ToolTip.text: "scaleFactor"
            }
            SpinBox {
                id: inputMinNeighbors
                implicitWidth: 50
                from: 1
                to: 10
                stepSize: 1

                onValueModified: appContext.params = {
                    "minNeighbors": value
                }
                ToolTip.visible: hovered
                ToolTip.text: "minNeighbors"
            }
        }
        Row {
            spacing: 10

            TextField {
                id: inputFiles
                placeholderText: qsTr("请输入文件路径或设备编号")
                background.implicitWidth: root.width - 160

                focus: true
                onAccepted: appContext.commit(text)
            }
            Button {
                implicitWidth: 50
                text: qsTr("选择")
                onClicked: fileDialog.open()
            }
            Button {
                implicitWidth: 50
                text: qsTr("提交")
                onClicked: inputFiles.accepted()
            }
        }
    }
}
