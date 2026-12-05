// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Pure-QML test for a rejected or asynchronous todo mutation.
import QtQuick
import "../../iarch/shell/components" as C

Item {
    id: root
    width: 300; height: 200
    property int requests: 0
    property bool requestedDone: false
    property var delegateItem: null
    C.TodoList {
        id: todo
        width: 240; height: 160
        items: [{id: "one", text: "Example", done: false}]
        onToggled: function(itemId, done) {
            if (itemId === "one") { root.requests++; root.requestedDone = done }
        }
    }
    // Geometry drives delegate creation: a ListView builds no delegate for a
    // zero-height viewport, so the list is a real size before anything is read.
    function exercise() {
        root.delegateItem = todo.itemAtIndex(0)
        if (!root.delegateItem || root.delegateItem.checked) return "delegate unavailable or wrong initial state"
        root.delegateItem.toggle()
        if (root.requests !== 1 || !root.requestedDone || root.delegateItem.checked) return "unconfirmed mutation appeared successful"
        todo.items = [{id: "one", text: "Example", done: true}]
        return "ok"
    }
    function verify() {
        root.delegateItem = todo.itemAtIndex(0)
        return root.delegateItem && root.delegateItem.checked ? "ok" : "confirmed model was not shown"
    }
}
