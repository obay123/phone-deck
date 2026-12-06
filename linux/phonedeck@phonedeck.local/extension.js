// Phone Deck helper: the window list for the Phone Deck server, on the session bus as org.phonedeck.Shell.
import Gio from 'gi://Gio';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

const IFACE = `<node>
  <interface name="org.phonedeck.Shell">
    <method name="Windows"><arg type="s" direction="out" name="json"/></method>
    <method name="Activate"><arg type="t" direction="in" name="id"/><arg type="b" direction="out" name="ok"/></method>
    <method name="Close"><arg type="t" direction="in" name="id"/><arg type="b" direction="out" name="ok"/></method>
  </interface>
</node>`;

function windows() {
    // what Alt+Tab shows, without the desktop icons window of the desktop icons extensions
    return global.display.get_tab_list(Meta.TabList.NORMAL_ALL, null)
        .filter(w => !w.skip_taskbar && !(w.get_wm_class() === 'gjs' && (w.get_title() ?? '').startsWith('Desktop Icons')));
}

function find(id) {
    return windows().find(w => Number(w.get_id()) === Number(id)) ?? null;
}

class Service {
    Windows() {
        const tracker = Shell.WindowTracker.get_default();
        const focus = global.display.focus_window;
        const list = windows().map(w => ({
            id: Number(w.get_id()),
            pid: w.get_pid(),
            title: w.get_title() ?? '',
            app: tracker.get_window_app(w)?.get_id() ?? '',
            wmclass: w.get_wm_class() ?? '',
        }));
        return JSON.stringify({windows: list, active: focus ? Number(focus.get_id()) : null});
    }

    Activate(id) {
        const w = find(id);
        if (!w)
            return false;
        const t = global.get_current_time();
        const ws = w.get_workspace();
        if (ws && ws !== global.workspace_manager.get_active_workspace())
            ws.activate_with_focus(w, t);
        else
            w.activate(t);
        return true;
    }

    Close(id) {
        const w = find(id);
        if (!w)
            return false;
        w.delete(global.get_current_time());
        return true;
    }
}

export default class PhoneDeckExtension extends Extension {
    enable() {
        this._obj = Gio.DBusExportedObject.wrapJSObject(IFACE, new Service());
        this._obj.export(Gio.DBus.session, '/org/phonedeck/Shell');
        this._name = Gio.bus_own_name_on_connection(Gio.DBus.session, 'org.phonedeck.Shell',
            Gio.BusNameOwnerFlags.NONE, null, null);
    }

    disable() {
        if (this._name)
            Gio.bus_unown_name(this._name);
        this._name = 0;
        this._obj?.unexport();
        this._obj = null;
    }
}
