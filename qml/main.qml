import QtQuick
import QtQuick.Window
import QtQuick.Controls

// qmllint disable unqualified

Window {
    width: 640
    height: 480
    visible: true
    title: qsTr("Hello World")

    Column {
        anchors.centerIn: parent
        spacing: 10
        Row {
            spacing: 10
            Button {
                text: qsTr("连接")
                onClicked: console.log("connect server ...")
            }
            Button {
                text: qsTr("断开")
                onClicked: console.log("disconnet server ...")
            }
        }
        Row {
            spacing: 10
            Button {
                text: qsTr("提交")
                onClicked: console.log("commit server!", pyObject.commit())
            }
            Button {
                text: qsTr("清空")
                onClicked: console.log("clear input!")
            }
        }
    }
}
