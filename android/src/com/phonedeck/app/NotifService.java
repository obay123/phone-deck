package com.phonedeck.app;

import android.app.Notification;
import android.content.pm.PackageManager;
import android.os.Bundle;
import android.service.notification.NotificationListenerService;
import android.service.notification.StatusBarNotification;

import org.json.JSONObject;

import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/** Sends the phone's notifications to the PC (shown there as Windows notifications). Off until turned on in Tools. */
public class NotifService extends NotificationListenerService {
    final ExecutorService bg = Executors.newSingleThreadExecutor();

    @Override
    public void onNotificationPosted(StatusBarNotification sbn) {
        try {
            if (!Pcs.prefs(this).getBoolean("notif", false) || getPackageName().equals(sbn.getPackageName())) return;
            Notification n = sbn.getNotification();
            if ((n.flags & (Notification.FLAG_ONGOING_EVENT | Notification.FLAG_GROUP_SUMMARY)) != 0) return;
            Bundle x = n.extras;
            CharSequence title = x.getCharSequence(Notification.EXTRA_TITLE), text = x.getCharSequence(Notification.EXTRA_TEXT);
            if (title == null && text == null) return;
            String app = sbn.getPackageName();
            try {
                PackageManager pm = getPackageManager();
                app = pm.getApplicationLabel(pm.getApplicationInfo(app, 0)).toString();
            } catch (Exception e) { }
            JSONObject pc = Pcs.cur(this);
            if (pc == null) return;
            String body = new JSONObject().put("app", app).put("title", title == null ? "" : title.toString())
                    .put("text", text == null ? "" : text.toString()).toString();
            String url = Pcs.base(this, pc) + "/api/do/phone_notify", key = pc.optString("key"), pin = Pcs.pin(this, pc);
            bg.execute(() -> Net.post(url, key, body, pin));
        } catch (Exception e) { }
    }

    @Override
    public void onDestroy() {
        bg.shutdownNow();
        super.onDestroy();
    }
}
