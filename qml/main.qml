import QtQuick
import QtQuick.Window
import QtQuick.Controls
import QtQuick.Dialogs
import Qt.labs.folderlistmodel

// qmllint disable unqualified

Window {
    id: window

    width: 360
    height: 120
    visible: true
    title: qsTr("Hello World")

    FolderListModel {
        id: folderModel

        folder: Qt.resolvedUrl("../models/haarcascades", window)
        nameFilters: ["*.xml"]
        showDirs: false

        onStatusChanged: {
            // console.log("folderModel status changed: " + status);
            if (status === FolderListModel.Ready) {
                inputModels.setDefaultFile("haarcascade_frontalface_default");
            }
        }
        function humanReadable(text: string): string {
            text = text.replace("haarcascade_", qsTr("级联分类器:"));
            if (text.includes("eye")) {
                text = text.replace("lefteye", qsTr("左眼"));
                text = text.replace("righteye", qsTr("右眼"));
                text = text.replace("eye", qsTr("眼睛"));
                text = text.replace("_tree_eyeglasses", qsTr(":带眼镜"));
                text = text.replace("_", ":");
            } else if (text.includes("face")) {
                text = text.replace("frontalface", qsTr("正脸"));
                text = text.replace("profileface", qsTr("侧脸"));
                text = text.replace("frontalcatface", qsTr("猫脸"));
                text = text.replace("_", ":");
            } else if (text.includes("smile")) {
                text = text.replace("smile", qsTr("微笑"));
                text = text.replace("_", ":");
            } else if (text.includes("body")) {
                text = text.replace("fullbody", qsTr("全身"));
                text = text.replace("upperbody", qsTr("上半身"));
                text = text.replace("lowerbody", qsTr("下半身"));
                text = text.replace("_", ":");
            }
            return text;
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
            scaleFactor.value = params.scaleFactor * scaleFactor.factor;
            minNeighbors.value = params.minNeighbors;
            detectEyes.checked = true;
            detectSmile.checked = false;
            detectProfile.checked = false;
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

                implicitWidth: window.width - 160
                model: folderModel
                displayText: folderModel.humanReadable(currentText)
                textRole: "fileBaseName"

                onActivated: appContext.model = currentText

                function setDefaultFile(file: string) {
                    currentIndex = inputModels.find(file);
                }
            }
            SpinBox {
                id: scaleFactor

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
                id: minNeighbors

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
                implicitWidth: window.width - 160
                placeholderText: qsTr("请输入文件路径或设备编号")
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
    Pane {
        id: advancedPanels
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        visible: false

        Row {
            anchors.fill: parent

            CheckBox {
                id: detectEyes
                text: qsTr("检测眼睛")
                onToggled: appContext.params = {
                    "detectEyes": checked
                }
            }
            CheckBox {
                id: detectSmile
                text: qsTr("检测笑容")
                onToggled: appContext.params = {
                    "detectSmile": checked
                }
            }
            CheckBox {
                id: detectProfile
                text: qsTr("检测侧脸")
                onToggled: appContext.params = {
                    "detectProfile": checked
                }
            }
            Item {
                width: 5
                height: 1
            }
            TextField {
                id: advancedParams
                anchors.verticalCenter: parent.verticalCenter
                implicitWidth: parent.width - 250
                placeholderText: qsTr("其他参数")
                onAccepted: appContext.params = {
                    "advancedParams": text
                }
            }
        }
    }
    ToolButton {
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        text: advancedPanels.visible ? "⇲" : "⇱"
        onClicked: advancedPanels.visible = !advancedPanels.visible
    }
}
