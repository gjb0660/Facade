import QtQuick
import QtQuick.Window
import QtQuick.Controls
import QtQuick.Dialogs

// qmllint disable unqualified

Window {
    id: root

    width: 360
    height: 120
    visible: true
    title: qsTr("Hello World")

    Column {
        anchors.centerIn: parent
        spacing: 10

        Row {
            spacing: 10

            TextField {
                id: inputUrl
                text: "ws://localhost:18546/"
                placeholderText: qsTr("请输入WebSocket地址")
                background.implicitWidth: root.width - 160

                KeyNavigation.down: inputFiles
                onAccepted: inputFiles.focus = true
            }
            Button {
                implicitWidth: 50
                text: qsTr("连接")
                onClicked: console.log("connect server ...")
            }
            Button {
                implicitWidth: 50
                text: qsTr("断开")
                onClicked: console.log("disconnet server ...")
            }
        }
        Row {
            spacing: 10

            FileDialog {
                id: fileDialog
                title: "选择文件"
                nameFilters: ["Image files (*.png *.jpg *.bmp)", "All files (*)"]
                onAccepted: {
                    inputFiles.text = appContext.toLocalFile(selectedFile);
                    inputFiles.accepted();
                }
            }
            TextField {
                id: inputFiles
                placeholderText: qsTr("请输入发送的内容")
                background.implicitWidth: root.width - 160

                focus: true
                KeyNavigation.up: inputUrl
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
