package com.phonedeck.app;

import android.Manifest;
import android.app.Activity;
import android.app.KeyguardManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.ComponentName;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.SharedPreferences;
import android.content.pm.ActivityInfo;
import android.content.pm.PackageInstaller;
import android.content.pm.PackageManager;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.hardware.biometrics.BiometricManager;
import android.hardware.biometrics.BiometricPrompt;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkRequest;
import android.net.Uri;
import android.net.http.SslError;
import android.os.Build;
import android.os.Bundle;
import android.os.CancellationSignal;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.provider.MediaStore;
import android.provider.Settings;
import android.view.KeyEvent;
import android.view.Surface;
import android.view.View;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.SslErrorHandler;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.Toast;
import android.app.AlertDialog;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.InputStream;
import java.io.OutputStream;
import java.math.BigInteger;
import java.net.HttpURLConnection;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Phone Deck: the deck page from the PC in a full-screen view, plus what a browser tab cannot do:
 * finds the PC by itself on any network, stays paired (with several PCs), talks to the PC encrypted,
 * keeps the screen on, volume buttons, fingerprint, air mouse, notifications both ways, wake-on-LAN,
 * and updates itself from the PC.
 */
public class MainActivity extends Activity {
    static final String CONNECT = "file:///android_asset/connect.html";
    static final String INSTALLED = "com.phonedeck.app.INSTALLED";
    static final int PICK_FILES = 7, ASK_MEDIA = 8, ASK_NOTIF = 9;

    WebView web;
    SharedPreferences prefs;
    final Handler ui = new Handler(Looper.getMainLooper());
    final ExecutorService bg = Executors.newCachedThreadPool();
    volatile String cut = "[]";    // camera holes, in page pixels
    volatile String base, pin;     // where the deck is shown from, and the certificate it must have
    volatile boolean onDeck, checking, finding, adding, polling;
    boolean locked, authing;
    long lastCheck;
    ValueCallback<Uri[]> fileCb;
    PermissionRequest mediaAsk;
    ConnectivityManager.NetworkCallback netCb;
    SensorEventListener gyroL, flipL;
    int flipSt = -1, flipWant = -1;
    long flipSince;
    BroadcastReceiver installed;

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        prefs = Pcs.prefs(this);
        Window w = getWindow();
        WindowManager.LayoutParams lp = w.getAttributes();
        lp.layoutInDisplayCutoutMode = Build.VERSION.SDK_INT >= 30
                ? WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_ALWAYS
                : WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
        w.setAttributes(lp);
        try {  // Xiaomi: draw next to the camera (notch flags: immersive, portrait, landscape)
            Window.class.getMethod("addExtraFlags", int.class).invoke(w, 0x100 | 0x200 | 0x400);
        } catch (Exception e) { }
        setRequestedOrientation(prefs.getBoolean("landscape", true)
                ? ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE : ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED);
        NotificationChannel ch = new NotificationChannel("pc", "PC alerts", NotificationManager.IMPORTANCE_HIGH);
        ch.setDescription("Battery, routines and other alerts from your PC");
        getSystemService(NotificationManager.class).createNotificationChannel(ch);

        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(0xff07080b);
        web = new WebView(this);
        web.setBackgroundColor(0xff07080b);
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setTextZoom(100);   // the phone's big-font setting would break the key layout
        s.setAllowFileAccess(false);
        s.setOffscreenPreRaster(true);   // smoother: the page is drawn ahead, also while it scrolls
        web.addJavascriptInterface(new Bridge(), "DeckApp");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                Uri u = r.getUrl();
                String b = base;
                if (u.toString().startsWith(CONNECT) || (b != null && u.toString().startsWith(b))) return false;
                try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (Exception e) { }
                return true;   // other websites open in the browser, not in the deck
            }

            /** The PC's certificate is its own (not from a company), so the page is only trusted
             *  when it is exactly the certificate this phone was paired with. */
            @Override
            public void onReceivedSslError(WebView v, SslErrorHandler h, SslError err) {
                String fp = null;
                try { fp = Net.sha256(err.getCertificate().getX509Certificate().getEncoded()); } catch (Exception e) { }
                String p = pin, b = base;
                // live links (camera, mic, sound) are wss:// while the page is https://: the same PC
                String u = err.getUrl() == null ? null : err.getUrl().replaceFirst("^wss://", "https://").replaceFirst("^ws://", "http://");
                if (p != null && p.equalsIgnoreCase(fp) && b != null && u != null && u.startsWith(b)) h.proceed();
                else {
                    h.cancel();
                    js("window.toast&&toast('This is not your PC: its certificate changed. Pair again if you reinstalled Phone Deck.',1)");
                }
            }

            @Override
            public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
                if (r.isForMainFrame() && onDeck) { onDeck = false; screenOn(false); find(true); }
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
                if (fileCb != null) fileCb.onReceiveValue(null);
                fileCb = cb;
                try {
                    Intent i = p.createIntent();
                    if (p.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE) i.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
                    startActivityForResult(i, PICK_FILES);
                    return true;
                } catch (Exception e) {
                    fileCb = null;
                    return false;
                }
            }

            /** phone as microphone or webcam for the PC: only the deck page may ask */
            @Override
            public void onPermissionRequest(PermissionRequest r) {
                ui.post(() -> {
                    String b = base;
                    if (b == null || !b.startsWith(r.getOrigin().toString().replaceAll("/$", ""))) { r.deny(); return; }
                    List<String> need = new ArrayList<>();
                    for (String res : r.getResources()) {
                        if (PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(res) && checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED)
                            need.add(Manifest.permission.RECORD_AUDIO);
                        if (PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(res) && checkSelfPermission(Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED)
                            need.add(Manifest.permission.CAMERA);
                    }
                    if (need.isEmpty()) { grantMedia(r); return; }
                    if (mediaAsk != null) mediaAsk.deny();
                    mediaAsk = r;
                    requestPermissions(need.toArray(new String[0]), ASK_MEDIA);
                });
            }
        });
        root.addView(web, new FrameLayout.LayoutParams(-1, -1));
        setContentView(root);
        // the page fills the whole screen, camera side included; it bends its buttons around the camera
        root.setOnApplyWindowInsetsListener((v, in) -> {
            JSONArray a = new JSONArray();
            android.view.DisplayCutout dc = in.getDisplayCutout();
            float d = getResources().getDisplayMetrics().density;
            if (dc != null) for (android.graphics.Rect r : dc.getBoundingRects()) {
                JSONArray b = new JSONArray();
                b.put(Math.round(r.left / d)); b.put(Math.round(r.top / d)); b.put(Math.round(r.right / d)); b.put(Math.round(r.bottom / d));
                a.put(b);
            }
            if (!a.toString().equals(cut)) { cut = a.toString(); js("window.onCutout&&onCutout(" + cut + ")"); }
            return in;
        });
        fullScreen();
        locked = prefs.getBoolean("lock", false);
        web.loadUrl(CONNECT);
        watchNetwork();
        watchInstall();
        openLink(getIntent());
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        openLink(i);
    }

    /** Local networks and Tailscale only: a link may come from any web page, but never sends the app to the internet. */
    static boolean nearAddress(String ip) {
        String[] b = ip.split("\\.");
        if (b.length != 4) return false;
        try {
            int x = Integer.parseInt(b[0]), y = Integer.parseInt(b[1]);
            for (String part : b) { int n = Integer.parseInt(part); if (n < 0 || n > 255) return false; }
            return x == 10 || (x == 192 && y == 168) || (x == 172 && y >= 16 && y <= 31) || tailscale(ip);
        } catch (NumberFormatException e) {
            return false;
        }
    }

    /** "Open in app" from the deck page in Chrome: phonedeck://connect?a=192.168.1.20:8765&k=KEY.
     *  The PC must answer with that key, and the person says Yes, before the app keeps it. */
    void openLink(Intent i) {
        Uri u = i == null ? null : i.getData();
        if (u == null || !"phonedeck".equals(u.getScheme()) || !"connect".equals(u.getHost())) return;
        setIntent(new Intent());  // handled once, not again after a restart
        String a = u.getQueryParameter("a"), key = u.getQueryParameter("k");
        if (a == null || key == null || key.trim().isEmpty()) return;
        String ip = a.contains(":") ? a.substring(0, a.indexOf(':')) : a;
        int port = 8765;
        try { if (a.contains(":")) port = Integer.parseInt(a.substring(a.indexOf(':') + 1)); } catch (Exception e) { return; }
        if (!nearAddress(ip) || port < 1 || port > 65535) {
            Toast.makeText(this, "Phone Deck: that address is not on your network.", Toast.LENGTH_LONG).show();
            return;
        }
        final int pt = port;
        bg.execute(() -> {
            JSONObject h = Net.hello(ip, pt, 3000);
            boolean ok = h != null && Net.keyOk("http://" + ip + ":" + pt, key.trim(), null);
            ui.post(() -> {
                if (!ok) { Toast.makeText(this, "Phone Deck: the PC at " + a + " did not answer, or the key is wrong.", Toast.LENGTH_LONG).show(); return; }
                new AlertDialog.Builder(this)
                        .setTitle("Connect to " + h.optString("name", "this PC") + "?")
                        .setMessage("Phone Deck will control " + h.optString("name", "this PC") + " at " + a
                                + ".\n\nOnly say Yes if you just tapped \"Open in app\" on your own PC's deck page.")
                        .setPositiveButton("Connect", (d, w) -> new Bridge().manual(a, key))
                        .setNegativeButton("Cancel", null)
                        .show();
            });
        });
    }

    void grantMedia(PermissionRequest r) {
        List<String> ok = new ArrayList<>();
        for (String res : r.getResources()) {
            if (PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(res) && checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) ok.add(res);
            if (PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(res) && checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) ok.add(res);
        }
        if (ok.isEmpty()) r.deny(); else r.grant(ok.toArray(new String[0]));
    }

    @Override
    public void onRequestPermissionsResult(int req, String[] perms, int[] res) {
        if (req == ASK_MEDIA && mediaAsk != null) { grantMedia(mediaAsk); mediaAsk = null; }
        if (req == ASK_PHOTOS) js("window.onPhotoPerm&&onPhotoPerm(" + (res.length > 0 && res[0] == PackageManager.PERMISSION_GRANTED ? 1 : 0) + ")");
    }

    // ------------------------------------------------------------ screen
    void fullScreen() {
        Window w = getWindow();
        if (Build.VERSION.SDK_INT >= 30) {
            w.setDecorFitsSystemWindows(false);
            WindowInsetsController c = w.getInsetsController();
            if (c != null) {
                c.hide(WindowInsets.Type.systemBars());
                c.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
            }
        } else {
            w.getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_FULLSCREEN
                    | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                    | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        }
    }

    @Override
    public void onWindowFocusChanged(boolean has) {
        super.onWindowFocusChanged(has);
        if (has) fullScreen();
    }

    void screenOn(boolean on) {
        ui.post(() -> {
            if (on) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
            else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        });
    }

    void js(String code) {
        ui.post(() -> web.evaluateJavascript(code, null));
    }

    /** a short message on whichever page is shown */
    void toast(String msg, boolean bad) {
        js("window.ui&&ui.note?ui.note(" + q(msg) + "):window.toast&&toast(" + q(msg) + (bad ? ",1" : "") + ")");
    }

    static String q(String s) {
        return JSONObject.quote(s == null ? "" : s);
    }

    // ------------------------------------------------------------ the PC
    JSONObject pc() { return Pcs.cur(this); }

    void showDeck(JSONObject p) {
        adding = false;
        Pcs.put(this, p);
        Pcs.setCur(this, p.optString("id"));
        base = Pcs.base(this, p);
        pin = Pcs.pin(this, p);
        onDeck = true;
        screenOn(true);
        String url = base + "/?k=" + Uri.encode(p.optString("key"));
        ui.post(() -> { web.loadUrl(url); web.clearHistory(); });
        if (Build.VERSION.SDK_INT >= 33 && !prefs.getBoolean("askedNotif", false)) {
            prefs.edit().putBoolean("askedNotif", true).apply();
            ui.post(() -> requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, ASK_NOTIF));
        }
    }

    void showConnect() {
        onDeck = false;
        base = null;
        pin = null;
        screenOn(false);
        ui.post(() -> web.loadUrl(CONNECT));
    }

    /** Fills in what the PC says about itself. A PC paired by app 1.x has no fingerprint yet: take it now,
     *  only when the plain answer and the encrypted port show the same certificate. */
    void learn(JSONObject p, JSONObject hello) {
        try {
            p.put("ip", hello.optString("ip")).put("name", hello.optString("name", p.optString("name")));
            if (hello.has("addrs")) p.put("addrs", hello.optJSONArray("addrs"));  // Wi-Fi and Tailscale addresses
            if (hello.has("tls")) p.put("tls", hello.optInt("tls"));
            if (hello.has("wake")) p.put("wake", hello.optJSONArray("wake"));
            if (p.optString("fp").isEmpty() && Pcs.secure(this) && hello.optInt("tls") > 0) {
                String fp = Net.peek(hello.optString("ip"), hello.optInt("tls"));
                if (fp != null && fp.equalsIgnoreCase(hello.optString("fp"))) p.put("fp", fp);
            }
        } catch (Exception e) { }
    }

    /** Tailscale gives addresses in 100.64.0.0/10. */
    static boolean tailscale(String ip) {
        String[] b = ip.split("\\.");
        try { return b.length == 4 && b[0].equals("100") && Integer.parseInt(b[1]) >= 64 && Integer.parseInt(b[1]) <= 127; }
        catch (NumberFormatException e) { return false; }
    }

    /** The PC's addresses in the order to try: its local ones (Wi-Fi, hotspot, cable) first, Tailscale last. */
    static List<String> addrs(JSONObject p) {
        List<String> l = new ArrayList<>();
        JSONArray a = p.optJSONArray("addrs");
        if (a != null) for (int i = 0; i < a.length(); i++) { String s = a.optString(i); if (!s.isEmpty() && !l.contains(s)) l.add(s); }
        String ip = p.optString("ip");
        if (!ip.isEmpty() && !l.contains(ip)) l.add(tailscale(ip) ? l.size() : 0, ip);
        List<String> local = new ArrayList<>(), ts = new ArrayList<>();
        for (String s : l) (tailscale(s) ? ts : local).add(s);
        local.addAll(ts);
        return local;
    }

    /** The first of the PC's addresses that answers as this same PC; null when none does. */
    static JSONObject reach(JSONObject p, int port, int ms, boolean localOnly) {
        String id = p.optString("id");
        for (String ip : addrs(p)) {
            if (localOnly && tailscale(ip)) continue;
            JSONObject h = Net.hello(ip, port, ms);
            if (h != null && id.equals(h.optString("id"))) return h;
        }
        return null;
    }

    /** Looks for the saved PC: its known addresses (local first, then Tailscale), then every network the phone is on. */
    void find(boolean fromDeck) {
        JSONObject p = pc();
        if (p == null) { if (!fromDeck) js("ui.start()"); else showConnect(); return; }
        if (finding) return;
        String id = p.optString("id");
        finding = true;
        if (!fromDeck) js("ui.state('find'," + q(p.optString("name", "your PC")) + ")");
        bg.execute(() -> {
            try {
                int port = p.optInt("port", 8765);
                JSONObject h = reach(p, port, 900, false);
                if (h == null) {
                    for (int i = 0; i < 3 && h == null; i++) {
                        for (JSONObject o : Net.scan(port, id)) if (id.equals(o.optString("id"))) h = o;
                        if (h == null && i < 2) Thread.sleep(1500);
                    }
                }
                if (h != null) {
                    learn(p, h);
                    if (!onDeck || !Pcs.base(this, p).equals(base)) showDeck(p);
                    else Pcs.put(this, p);
                } else if (!onDeck) {
                    js("ui.state('missing'," + q(p.optString("name", "your PC")) + ")");
                }
            } catch (Exception e) {
                if (!onDeck) js("ui.state('missing'," + q(p.optString("name", "your PC")) + ")");
            } finally {
                finding = false;
            }
        });
    }

    /** The page lost the PC, or the network changed: check, and move to the new address if it moved. */
    void recheck() {
        long now = System.currentTimeMillis();
        JSONObject p = pc();
        if (!onDeck || checking || p == null || now - lastCheck < 4000) return;
        lastCheck = now;
        checking = true;
        bg.execute(() -> {
            try {
                int port = p.optInt("port", 8765);
                if (tailscale(p.optString("ip"))) {  // on Tailscale: back on the PC's Wi-Fi? the direct way is faster
                    JSONObject near = reach(p, port, 700, true);
                    if (near != null) { learn(p, near); showDeck(p); return; }
                }
                JSONObject h = Net.hello(p.optString("ip"), port, 1200);
                if (h == null || !h.optString("id").equals(p.optString("id"))) find(true);
            } finally {
                checking = false;
            }
        });
    }

    void watchNetwork() {
        ConnectivityManager cm = (ConnectivityManager) getSystemService(Context.CONNECTIVITY_SERVICE);
        netCb = new ConnectivityManager.NetworkCallback() {
            @Override public void onAvailable(Network n) { ui.postDelayed(MainActivity.this::onNetwork, 2500); }
            @Override public void onLost(Network n) { ui.postDelayed(MainActivity.this::onNetwork, 2500); }
        };
        try { cm.registerNetworkCallback(new NetworkRequest.Builder().build(), netCb); } catch (Exception e) { }
    }

    void onNetwork() {
        if (onDeck) { lastCheck = 0; recheck(); }
        else if (pc() != null && !finding && !adding) find(false);
    }

    /** 4 digits made from the certificate the phone sees; the PC makes them from its own. Same digits = no one in between. */
    static String code(String fp, String nonce) {
        byte[] h;
        try { h = java.security.MessageDigest.getInstance("SHA-256").digest((fp + ":" + nonce).getBytes(StandardCharsets.UTF_8)); }
        catch (Exception e) { return "0000"; }
        return String.format("%04d", new BigInteger(1, h).mod(BigInteger.valueOf(10000)).intValue());
    }

    // ------------------------------------------------------------ alerts from the PC while the app is in the background
    void pollAlerts() {
        if (polling) return;
        polling = true;
        bg.execute(() -> {
            long after = -1;
            int id = 100;
            while (polling) {
                try {
                    JSONObject p = pc();
                    if (p != null) {
                        JSONObject r = Net.json(Net.get(Pcs.base(this, p) + "/api/alerts?after=" + Math.max(after, 0), p.optString("key"), Pcs.pin(this, p)), false);
                        if (r != null) {
                            JSONArray a = r.optJSONArray("alerts");
                            if (after >= 0 && a != null) for (int i = 0; i < a.length(); i++) {
                                JSONObject al = a.getJSONObject(i);
                                notify(id++, al.optString("title"), al.optString("text"));
                            }
                            after = r.optLong("n", after);
                        }
                    }
                    Thread.sleep(5000);
                } catch (InterruptedException e) {
                    return;
                } catch (Exception e) { }
            }
        });
    }

    void notify(int id, String title, String text) {
        try {
            Intent open = new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP);
            PendingIntent pi = PendingIntent.getActivity(this, 0, open, PendingIntent.FLAG_IMMUTABLE);
            Notification n = new Notification.Builder(this, "pc").setSmallIcon(android.R.drawable.stat_notify_more)
                    .setContentTitle(title).setContentText(text).setStyle(new Notification.BigTextStyle().bigText(text))
                    .setContentIntent(pi).setAutoCancel(true).build();
            getSystemService(NotificationManager.class).notify(id, n);
        } catch (Exception e) { }
    }

    // ------------------------------------------------------------ fingerprint
    interface Done { void done(boolean ok); }

    void authenticate(String title, Done done) {
        KeyguardManager km = getSystemService(KeyguardManager.class);
        if (km == null || !km.isDeviceSecure()) { done.done(true); return; }   // no screen lock on the phone: nothing to check
        try {
            BiometricPrompt.Builder b = new BiometricPrompt.Builder(this).setTitle(title).setSubtitle("Phone Deck");
            if (Build.VERSION.SDK_INT >= 30) b.setAllowedAuthenticators(BiometricManager.Authenticators.BIOMETRIC_WEAK | BiometricManager.Authenticators.DEVICE_CREDENTIAL);
            else b.setDeviceCredentialAllowed(true);
            b.build().authenticate(new CancellationSignal(), getMainExecutor(), new BiometricPrompt.AuthenticationCallback() {
                @Override public void onAuthenticationSucceeded(BiometricPrompt.AuthenticationResult r) { done.done(true); }
                @Override public void onAuthenticationError(int code, CharSequence msg) { done.done(false); }
            });
        } catch (Exception e) {
            done.done(false);
        }
    }

    void unlock() {
        if (!locked || authing) return;
        authing = true;
        web.setVisibility(View.INVISIBLE);
        authenticate("Open Phone Deck", ok -> {
            authing = false;
            if (ok) { locked = false; web.setVisibility(View.VISIBLE); }
            else moveTaskToBack(true);
        });
    }

    // ------------------------------------------------------------ air mouse
    void gyro(boolean on) {
        SensorManager sm = getSystemService(SensorManager.class);
        if (gyroL != null) { sm.unregisterListener(gyroL); gyroL = null; }
        if (!on) return;
        Sensor g = sm.getDefaultSensor(Sensor.TYPE_GYROSCOPE);
        if (g == null) { toast("This phone has no gyroscope.", true); return; }
        Sensor grav = sm.getDefaultSensor(Sensor.TYPE_GRAVITY);
        final float[] up = {0, 0, 1};   // which way is up, in the phone's own axes (flat on a table until known)
        gyroL = new SensorEventListener() {
            public void onSensorChanged(SensorEvent e) {
                if (e.sensor.getType() == Sensor.TYPE_GRAVITY) {
                    float n = (float) Math.sqrt(e.values[0] * e.values[0] + e.values[1] * e.values[1] + e.values[2] * e.values[2]);
                    if (n > 1) { up[0] = e.values[0] / n; up[1] = e.values[1] / n; up[2] = e.values[2] / n; }
                    return;
                }
                float wx = e.values[0], wy = e.values[1], wz = e.values[2];
                // left/right = turning around the real vertical, so it works flat, upright or anything between
                float yaw = wx * up[0] + wy * up[1] + wz * up[2];
                // up/down = tilting around the screen's left-right line, made level
                int rot = getDisplay() == null ? 0 : getDisplay().getRotation();
                float rx = rot == Surface.ROTATION_180 ? -1 : rot == Surface.ROTATION_0 ? 1 : 0;
                float ry = rot == Surface.ROTATION_90 ? -1 : rot == Surface.ROTATION_270 ? 1 : 0;
                float d = rx * up[0] + ry * up[1];
                float hx = rx - d * up[0], hy = ry - d * up[1], hz = -d * up[2];
                float hn = (float) Math.sqrt(hx * hx + hy * hy + hz * hz);
                float pitch = hn < 0.3f ? 0 : (wx * hx + wy * hy + wz * hz) / hn;
                float k = 25f;
                float dx = Math.abs(yaw) < 0.03f ? 0 : -yaw * k, dy = Math.abs(pitch) < 0.03f ? 0 : -pitch * k;
                if (dx != 0 || dy != 0) js("window.onGyro&&onGyro(" + dx + "," + dy + ")");
            }
            public void onAccuracyChanged(Sensor s, int a) { }
        };
        if (grav != null) sm.registerListener(gyroL, grav, SensorManager.SENSOR_DELAY_UI);
        sm.registerListener(gyroL, g, SensorManager.SENSOR_DELAY_GAME);
    }

    // ------------------------------------------------------------ flip to mute: face down / face up
    void flip(boolean on) {
        SensorManager sm = getSystemService(SensorManager.class);
        if (flipL != null) { sm.unregisterListener(flipL); flipL = null; }
        if (!on) return;
        Sensor s = sm.getDefaultSensor(Sensor.TYPE_GRAVITY);
        if (s == null) s = sm.getDefaultSensor(Sensor.TYPE_ACCELEROMETER);
        if (s == null) { toast("This phone has no motion sensor.", true); return; }
        flipSt = -1; flipWant = -1;
        flipL = new SensorEventListener() {
            public void onSensorChanged(SensorEvent e) {
                float z = e.values[2];
                int w = z < -8f ? 1 : z > -4f ? 0 : flipWant;   // 1 = screen facing the desk
                long now = SystemClock.uptimeMillis();
                if (w != flipWant) { flipWant = w; flipSince = now; }
                if (w >= 0 && w != flipSt && now - flipSince > (w == 1 ? 800 : 300)) {
                    flipSt = w;
                    js("window.onFlip&&onFlip(" + w + ")");
                }
            }
            public void onAccuracyChanged(Sensor x, int a) { }
        };
        sm.registerListener(flipL, s, SensorManager.SENSOR_DELAY_UI);
    }

    // ------------------------------------------------------------ desk knock: knocks on the desk next to the phone
    SensorEventListener knockL;
    volatile long lastTouch;
    float[] kLow = new float[3];
    float kBusy, kMax;
    long kLast, kFirst, kQuiet;
    int kCount;
    boolean kTest;

    @Override
    public boolean dispatchTouchEvent(android.view.MotionEvent e) {
        lastTouch = SystemClock.uptimeMillis();   // a tap on the screen shakes the phone too: not a knock
        return super.dispatchTouchEvent(e);
    }

    void knock(boolean on, float thr, boolean test) {
        SensorManager sm = getSystemService(SensorManager.class);
        if (knockL != null) { sm.unregisterListener(knockL); knockL = null; }
        if (!on) return;
        Sensor s = sm.getDefaultSensor(Sensor.TYPE_ACCELEROMETER);
        if (s == null) { toast("This phone has no motion sensor.", true); return; }
        // App 2.8: the app only reports bumps; the page decides what a knock is (so it can be tuned without a new app).
        // Each report: the strongest bump of the last 40 ms, how much the phone was moving before it, ms since a screen tap.
        kTest = test; kBusy = 0; kLow = null; kMax = 0;
        knockL = new SensorEventListener() {
            float before;
            public void onSensorChanged(SensorEvent e) {
                long now = SystemClock.uptimeMillis();
                float[] v = e.values;
                if (kLow == null) { kLow = new float[]{v[0], v[1], v[2]}; return; }
                float dx = v[0] - kLow[0], dy = v[1] - kLow[1], dz = v[2] - kLow[2];
                for (int i = 0; i < 3; i++) kLow[i] += (v[i] - kLow[i]) * 0.05f;   // the slow part: gravity and tilt
                float hit = (float) Math.sqrt(dx * dx + dy * dy + dz * dz);       // the sudden part: a knock
                if (kMax == 0) before = kBusy;                                     // movement just before this bump
                kBusy = kBusy * 0.97f + hit * 0.03f;
                if (hit > kMax) kMax = hit;
                if (now - kLast >= 40) {
                    if (kMax > 0.05f) js("window.onKnockRaw&&onKnockRaw(" + kMax + "," + before + "," + (now - lastTouch) + ")");
                    kMax = 0; kLast = now;
                }
            }
            public void onAccuracyChanged(Sensor x, int a) { }
        };
        sm.registerListener(knockL, s, 5000);   // 200 times a second: a knock lasts only a few hundredths
    }

    // ------------------------------------------------------------ room light: the light sensor next to the front camera
    SensorEventListener lightL;
    float luxSent = -1;
    long luxAt;

    void light(boolean on) {
        SensorManager sm = getSystemService(SensorManager.class);
        if (lightL != null) { sm.unregisterListener(lightL); lightL = null; }
        if (!on) return;
        Sensor s = sm.getDefaultSensor(Sensor.TYPE_LIGHT);
        if (s == null) { js("window.onLux&&onLux(-1)"); return; }
        luxSent = -1;
        lightL = new SensorEventListener() {
            public void onSensorChanged(SensorEvent e) {
                float lux = e.values[0];
                long now = SystemClock.uptimeMillis();
                boolean big = luxSent < 0 || Math.abs(lux - luxSent) > Math.max(5f, luxSent * 0.25f);
                if (now - luxAt > (big ? 1500 : 8000)) { luxSent = lux; luxAt = now; js("window.onLux&&onLux(" + lux + ")"); }
            }
            public void onAccuracyChanged(Sensor x, int a) { }
        };
        sm.registerListener(lightL, s, SensorManager.SENSOR_DELAY_NORMAL);
    }

    // ------------------------------------------------------------ charger: plugged in or not
    android.content.BroadcastReceiver powerR;

    boolean charging() {
        Intent b = registerReceiver(null, new android.content.IntentFilter(Intent.ACTION_BATTERY_CHANGED));
        return b != null && b.getIntExtra(android.os.BatteryManager.EXTRA_PLUGGED, 0) != 0;
    }

    void power(boolean on) {
        if (powerR != null) { try { unregisterReceiver(powerR); } catch (Exception e) { } powerR = null; }
        if (!on) return;
        powerR = new android.content.BroadcastReceiver() {
            public void onReceive(Context c, Intent i) {
                js("window.onCharge&&onCharge(" + (Intent.ACTION_POWER_CONNECTED.equals(i.getAction()) ? 1 : 0) + ")");
            }
        };
        android.content.IntentFilter f = new android.content.IntentFilter(Intent.ACTION_POWER_CONNECTED);
        f.addAction(Intent.ACTION_POWER_DISCONNECTED);
        if (Build.VERSION.SDK_INT >= 33) registerReceiver(powerR, f, Context.RECEIVER_NOT_EXPORTED);
        else registerReceiver(powerR, f);
    }

    // ------------------------------------------------------------ desk dial: the phone flat on the desk, turned like a knob
    SensorEventListener dialL;
    float dialLast = Float.NaN, dialAcc;
    long dialAt;

    void dial(boolean on) {
        SensorManager sm = getSystemService(SensorManager.class);
        if (dialL != null) { sm.unregisterListener(dialL); dialL = null; }
        if (!on) return;
        Sensor s = sm.getDefaultSensor(Sensor.TYPE_GAME_ROTATION_VECTOR);
        if (s == null) s = sm.getDefaultSensor(Sensor.TYPE_ROTATION_VECTOR);
        if (s == null) { toast("This phone has no rotation sensor.", true); return; }
        dialLast = Float.NaN; dialAcc = 0;
        dialL = new SensorEventListener() {
            final float[] m = new float[9], o = new float[3];
            public void onSensorChanged(SensorEvent e) {
                SensorManager.getRotationMatrixFromVector(m, e.values);
                SensorManager.getOrientation(m, o);
                float a = (float) Math.toDegrees(o[0]);       // turn around the up-down line
                if (!Float.isNaN(dialLast)) {
                    float d = a - dialLast;
                    if (d > 180) d -= 360; else if (d < -180) d += 360;
                    dialAcc += d;
                }
                dialLast = a;
                long now = SystemClock.uptimeMillis();
                if (Math.abs(dialAcc) >= 1f && now - dialAt > 30) { dialAt = now; float x = dialAcc; dialAcc = 0; js("window.onDial&&onDial(" + x + ")"); }
            }
            public void onAccuracyChanged(Sensor x, int a) { }
        };
        sm.registerListener(dialL, s, SensorManager.SENSOR_DELAY_GAME);
    }

    // ------------------------------------------------------------ wave control: the sensor next to the earpiece (near / far)
    SensorEventListener proxL;

    void prox(boolean on) {
        SensorManager sm = getSystemService(SensorManager.class);
        if (proxL != null) { sm.unregisterListener(proxL); proxL = null; }
        if (!on) return;
        Sensor s = sm.getDefaultSensor(Sensor.TYPE_PROXIMITY);
        if (s == null) { js("window.onProx&&onProx(-1)"); return; }
        final float near = Math.min(s.getMaximumRange(), 5f);
        proxL = new SensorEventListener() {
            int last = -1;
            public void onSensorChanged(SensorEvent e) {
                int n = e.values[0] < near ? 1 : 0;
                if (n != last) { last = n; js("window.onProx&&onProx(" + n + ")"); }
            }
            public void onAccuracyChanged(Sensor x, int a) { }
        };
        sm.registerListener(proxL, s, SensorManager.SENSOR_DELAY_FASTEST);
    }

    // ------------------------------------------------------------ flick to send: the phone's clipboard and newest photo
    static final int ASK_PHOTOS = 10;

    /** runs on the main thread and waits for the answer (the bridge calls come on another thread) */
    String onUi(java.util.concurrent.Callable<String> c) {
        java.util.concurrent.FutureTask<String> t = new java.util.concurrent.FutureTask<>(c);
        ui.post(t);
        try { return t.get(3, java.util.concurrent.TimeUnit.SECONDS); } catch (Exception e) { return ""; }
    }

    String photoPerm() { return Build.VERSION.SDK_INT >= 33 ? "android.permission.READ_MEDIA_IMAGES" : Manifest.permission.READ_EXTERNAL_STORAGE; }

    /** the newest photo as a small JPEG data URL; "ask" while the permission is being asked, "" if there is none */
    String lastPhoto() {
        if (checkSelfPermission(photoPerm()) != PackageManager.PERMISSION_GRANTED) {
            ui.post(() -> requestPermissions(new String[]{photoPerm()}, ASK_PHOTOS));
            return "ask";
        }
        try (android.database.Cursor c = getContentResolver().query(MediaStore.Images.Media.EXTERNAL_CONTENT_URI,
                new String[]{MediaStore.Images.Media._ID, MediaStore.Images.Media.DATE_ADDED}, null, null,
                MediaStore.Images.Media.DATE_ADDED + " DESC")) {
            if (c == null || !c.moveToFirst()) return "";
            Uri u = android.content.ContentUris.withAppendedId(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, c.getLong(0));
            long added = c.getLong(1);
            android.graphics.Bitmap bm;
            if (Build.VERSION.SDK_INT >= 28) {
                bm = android.graphics.ImageDecoder.decodeBitmap(android.graphics.ImageDecoder.createSource(getContentResolver(), u), (d, info, src) -> {
                    int w = info.getSize().getWidth(), h = info.getSize().getHeight(), m = Math.max(w, h);
                    if (m > 2048) d.setTargetSize(w * 2048 / m, h * 2048 / m);
                    d.setAllocator(android.graphics.ImageDecoder.ALLOCATOR_SOFTWARE);
                });
            } else {
                bm = MediaStore.Images.Media.getBitmap(getContentResolver(), u);
            }
            java.io.ByteArrayOutputStream o = new java.io.ByteArrayOutputStream();
            bm.compress(android.graphics.Bitmap.CompressFormat.JPEG, 88, o);
            bm.recycle();
            return added + "|data:image/jpeg;base64," + android.util.Base64.encodeToString(o.toByteArray(), android.util.Base64.NO_WRAP);
        } catch (Exception e) {
            return "";
        }
    }

    // ------------------------------------------------------------ updating the app from the PC
    static int[] ver(String v) {
        String[] p = v.split("\\.");
        int[] o = new int[3];
        for (int i = 0; i < 3 && i < p.length; i++) try { o[i] = Integer.parseInt(p[i].replaceAll("\\D", "")); } catch (Exception e) { }
        return o;
    }

    static boolean newer(String a, String b) {
        int[] x = ver(a), y = ver(b);
        for (int i = 0; i < 3; i++) if (x[i] != y[i]) return x[i] > y[i];
        return false;
    }

    void checkApp() {
        JSONObject p = pc();
        if (p == null) return;
        String b = Pcs.base(this, p), key = p.optString("key"), pn = Pcs.pin(this, p);
        bg.execute(() -> {
            JSONObject r = Net.json(Net.get(b + "/api/apk", key, pn), false);
            if (r == null) { toast("The PC has no app file.", true); return; }
            String v = r.optString("v");
            if (!newer(v, BuildConfig.VERSION)) { toast("You have the newest app (" + BuildConfig.VERSION + ").", false); return; }
            if (!getPackageManager().canRequestPackageInstalls()) {
                toast("Allow Phone Deck to install apps, then tap Update again.", false);
                ui.post(() -> startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + getPackageName()))));
                return;
            }
            toast("Downloading app " + v + "…", false);
            HttpURLConnection c = null;
            try {
                PackageInstaller pi = getPackageManager().getPackageInstaller();
                PackageInstaller.SessionParams sp = new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
                sp.setAppPackageName(getPackageName());
                int sid = pi.createSession(sp);
                try (PackageInstaller.Session s = pi.openSession(sid)) {
                    c = Net.open(b + r.optString("url"), pn, null);
                    c.setConnectTimeout(5000);
                    c.setReadTimeout(30000);
                    if (c.getResponseCode() != 200) throw new Exception("PC said " + c.getResponseCode());
                    try (InputStream in = c.getInputStream(); OutputStream out = s.openWrite("app.apk", 0, -1)) {
                        byte[] buf = new byte[64 * 1024];
                        for (int n; (n = in.read(buf)) > 0; ) out.write(buf, 0, n);
                    }
                    Intent i = new Intent(INSTALLED).setPackage(getPackageName());
                    s.commit(PendingIntent.getBroadcast(this, sid, i, PendingIntent.FLAG_UPDATE_CURRENT
                            | (Build.VERSION.SDK_INT >= 31 ? PendingIntent.FLAG_MUTABLE : 0)).getIntentSender());
                }
            } catch (Exception e) {
                toast("Update failed: " + e.getMessage(), true);
            } finally {
                if (c != null) c.disconnect();
            }
        });
    }

    void watchInstall() {
        installed = new BroadcastReceiver() {
            @Override public void onReceive(Context c, Intent i) {
                int st = i.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE);
                if (st == PackageInstaller.STATUS_PENDING_USER_ACTION) {
                    Intent confirm = i.getParcelableExtra(Intent.EXTRA_INTENT);
                    if (confirm != null) startActivity(confirm.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                } else if (st != PackageInstaller.STATUS_SUCCESS) {
                    toast("Update not installed: " + i.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE), true);
                }
            }
        };
        IntentFilter f = new IntentFilter(INSTALLED);
        if (Build.VERSION.SDK_INT >= 33) registerReceiver(installed, f, Context.RECEIVER_NOT_EXPORTED);
        else registerReceiver(installed, f);
    }

    // ------------------------------------------------------------ keys
    @Override
    public boolean dispatchKeyEvent(KeyEvent e) {
        int k = e.getKeyCode();
        if (onDeck && prefs.getBoolean("volKeys", true) && (k == KeyEvent.KEYCODE_VOLUME_UP || k == KeyEvent.KEYCODE_VOLUME_DOWN)) {
            if (e.getAction() == KeyEvent.ACTION_DOWN) {
                JSONObject p = pc();
                String b = base, pn = pin, key = p == null ? "" : p.optString("key");
                int step = k == KeyEvent.KEYCODE_VOLUME_UP ? 2 : -2;
                bg.execute(() -> Net.post(b + "/api/do/volstep", key, "{\"value\":" + step + "}", pn));
            }
            return true;
        }
        if (k == KeyEvent.KEYCODE_BACK) {
            if (e.getAction() == KeyEvent.ACTION_UP) {
                web.evaluateJavascript("!!(window.deckBack && deckBack())", v -> {
                    if (!"true".equals(v)) moveTaskToBack(true);
                });
            }
            return true;
        }
        return super.dispatchKeyEvent(e);
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        if (req != PICK_FILES || fileCb == null) { super.onActivityResult(req, res, data); return; }
        Uri[] out = null;
        if (res == RESULT_OK && data != null) {
            if (data.getClipData() != null) {
                out = new Uri[data.getClipData().getItemCount()];
                for (int i = 0; i < out.length; i++) out[i] = data.getClipData().getItemAt(i).getUri();
            } else if (data.getData() != null) {
                out = new Uri[]{data.getData()};
            }
        }
        fileCb.onReceiveValue(out);
        fileCb = null;
    }

    @Override
    protected void onResume() {
        super.onResume();
        polling = false;
        if (locked) unlock();
        if (onDeck) { lastCheck = 0; recheck(); }
    }

    @Override
    protected void onPause() {
        if (gyroL != null) { gyro(false); js("window.airOff&&airOff()"); }
        if (onDeck && !authing) pollAlerts();
        super.onPause();
    }

    @Override
    protected void onStop() {
        if (prefs.getBoolean("lock", false) && !authing) locked = true;
        super.onStop();
    }

    @Override
    protected void onDestroy() {
        polling = false;
        try { ((ConnectivityManager) getSystemService(Context.CONNECTIVITY_SERVICE)).unregisterNetworkCallback(netCb); } catch (Exception e) { }
        try { unregisterReceiver(installed); } catch (Exception e) { }
        gyro(false);
        flip(false);
        knock(false, 0, false);
        light(false);
        power(false);
        dial(false);
        bg.shutdownNow();
        web.destroy();
        super.onDestroy();
    }

    // ------------------------------------------------------------ files from the PC
    void saveDownload(String path) {
        String b = base, pn = pin;
        bg.execute(() -> {
            HttpURLConnection c = null;
            try {
                c = Net.open(b + path, pn, null);
                c.setConnectTimeout(5000);
                c.setReadTimeout(30000);
                if (c.getResponseCode() != 200) throw new Exception("PC said " + c.getResponseCode());
                String name = fileName(c.getHeaderField("Content-Disposition"));
                ContentValues v = new ContentValues();
                v.put(MediaStore.Downloads.DISPLAY_NAME, name);
                if (c.getContentType() != null) v.put(MediaStore.Downloads.MIME_TYPE, c.getContentType().split(";")[0]);
                v.put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/Phone Deck");
                v.put(MediaStore.Downloads.IS_PENDING, 1);
                Uri u = getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v);
                try (InputStream in = c.getInputStream(); OutputStream out = getContentResolver().openOutputStream(u)) {
                    byte[] buf = new byte[64 * 1024];
                    for (int n; (n = in.read(buf)) > 0; ) out.write(buf, 0, n);
                }
                v.clear();
                v.put(MediaStore.Downloads.IS_PENDING, 0);
                getContentResolver().update(u, v, null, null);
                js("toast(" + q("Saved in Downloads/Phone Deck: " + name) + ")");
            } catch (Exception e) {
                js("toast(" + q("Download failed: " + e.getMessage()) + ", 1)");
            } finally {
                if (c != null) c.disconnect();
            }
        });
    }

    static String fileName(String cd) {
        String name = "file";
        try {
            if (cd != null) {
                int i = cd.indexOf("filename*=UTF-8''");
                if (i >= 0) name = URLDecoder.decode(cd.substring(i + 17).split(";")[0].trim(), "UTF-8");
                else if ((i = cd.indexOf("filename=")) >= 0) name = cd.substring(i + 9).split(";")[0].replace("\"", "").trim();
            }
        } catch (Exception e) { }
        return name.replaceAll("[\\\\/:*?\"<>|]", "_");
    }

    boolean notifAllowed() {
        String s = Settings.Secure.getString(getContentResolver(), "enabled_notification_listeners");
        return s != null && s.contains(new ComponentName(this, NotifService.class).flattenToString());
    }

    // ------------------------------------------------------------ for the pages
    class Bridge {
        /** camera holes as [[left, top, right, bottom], ...] in page pixels */
        @JavascriptInterface
        public String cutout() { return cut; }

        @JavascriptInterface
        public String version() { return BuildConfig.VERSION; }

        /** what the phone says about the screen, to find out why a strip stays empty */
        @JavascriptInterface
        public String info() {
            StringBuilder b = new StringBuilder();
            try {
                View d = getWindow().getDecorView();
                int[] dl = new int[2], wl = new int[2];
                d.getLocationOnScreen(dl); web.getLocationOnScreen(wl);
                android.util.DisplayMetrics m = new android.util.DisplayMetrics();
                getWindowManager().getDefaultDisplay().getRealMetrics(m);
                b.append(Build.MANUFACTURER).append(' ').append(Build.MODEL).append(" Android ").append(Build.VERSION.SDK_INT)
                 .append(" app ").append(BuildConfig.VERSION)
                 .append("\nscreen ").append(m.widthPixels).append('x').append(m.heightPixels).append(" density ").append(m.density)
                 .append("\nwindow at ").append(dl[0]).append(',').append(dl[1]).append(" size ").append(d.getWidth()).append('x').append(d.getHeight())
                 .append("\npage at ").append(wl[0]).append(',').append(wl[1]).append(" size ").append(web.getWidth()).append('x').append(web.getHeight())
                 .append("\ncutout mode ").append(getWindow().getAttributes().layoutInDisplayCutoutMode)
                 .append("\nencrypted ").append(pin != null);
                WindowInsets in = d.getRootWindowInsets();
                if (in != null) {
                    b.append("\ninsets ").append(in.getSystemWindowInsetLeft()).append(',').append(in.getSystemWindowInsetTop())
                     .append(',').append(in.getSystemWindowInsetRight()).append(',').append(in.getSystemWindowInsetBottom());
                    if (in.getDisplayCutout() != null) b.append("\ncamera ").append(in.getDisplayCutout().getBoundingRects())
                     .append(" safe ").append(in.getDisplayCutout().getSafeInsetLeft()).append(',').append(in.getDisplayCutout().getSafeInsetRight());
                    else b.append("\ncamera none");
                }
            } catch (Exception e) { b.append("\nerror ").append(e); }
            return b.toString();
        }

        /** connect page: look for every PC with Phone Deck on the networks the phone is on */
        @JavascriptInterface
        public void scan() {
            bg.execute(() -> {
                JSONArray a = new JSONArray();
                for (JSONObject o : Net.scan(8765, null)) a.put(o);
                js("ui.found(" + a + ")");
            });
        }

        /** {id, name, version, add, wake, pcs: [{id, name, current}]} for the connect page */
        @JavascriptInterface
        public String saved() {
            JSONObject o = new JSONObject();
            try {
                JSONObject p = pc();
                o.put("id", p == null ? JSONObject.NULL : p.optString("id"));
                o.put("name", p == null ? "" : p.optString("name"));
                o.put("version", BuildConfig.VERSION);
                o.put("add", adding);
                JSONArray w = p == null ? null : p.optJSONArray("wake");
                o.put("wake", w != null && w.length() > 0);
                o.put("pcs", new JSONArray(pcs()));
            } catch (Exception e) { }
            return o.toString();
        }

        @JavascriptInterface
        public void findSaved() { adding = false; find(false); }

        /** Asks the PC for a key of its own for this phone; someone at the PC clicks Yes after checking the code.
         *  Encrypted: the code is made from the PC's certificate, so a stranger in between shows other digits. */
        @JavascriptInterface
        public void pair(String ip, int port) {
            bg.execute(() -> {
                try {
                    JSONObject h = Net.hello(ip, port, 3000);
                    if (h == null) { js("ui.fail(" + q("The PC did not answer.") + ")"); return; }
                    int tls = h.optInt("tls", 0);
                    String fp = tls > 0 && Pcs.secure(MainActivity.this) ? Net.peek(ip, tls) : null;
                    JSONObject b = new JSONObject().put("phone", Build.MANUFACTURER + " " + Build.MODEL), r;
                    if (fp != null) {
                        byte[] n = new byte[16];
                        new SecureRandom().nextBytes(n);
                        String nonce = Net.sha256(n).substring(0, 32);
                        b.put("nonce", nonce);
                        js("ui.code(" + q(code(fp, nonce)) + ")");
                        r = Net.pair(ip, tls, fp, b.toString());
                    } else {
                        String c = String.valueOf(1000 + new SecureRandom().nextInt(9000));
                        b.put("code", c);
                        js("ui.code(" + q(c) + ")");
                        r = Net.pairPlain("http://" + ip + ":" + port, b.toString());
                    }
                    if (r != null && r.optBoolean("ok")) {
                        JSONObject p = new JSONObject().put("id", r.getString("id")).put("name", r.optString("name"))
                                .put("key", r.getString("key")).put("ip", ip).put("port", port)
                                .put("tls", r.optInt("tls", tls)).put("fp", fp == null ? "" : fp);
                        if (h.optJSONArray("wake") != null) p.put("wake", h.optJSONArray("wake"));
                        showDeck(p);
                    } else {
                        js("ui.fail(" + q(r == null ? "The PC did not answer." : r.optString("error", "The PC said no.")) + ")");
                    }
                } catch (Exception e) {
                    js("ui.fail(" + q("The PC did not answer.") + ")");
                }
            });
        }

        /** typed by hand: address and the key printed under the QR code */
        @JavascriptInterface
        public void manual(String addr, String key) {
            bg.execute(() -> {
                try {
                    String a = addr.trim().replaceFirst("^https?://", "").replaceAll("/.*$", "");
                    String ip = a.contains(":") ? a.substring(0, a.indexOf(':')) : a;
                    int port = 8765;
                    try { if (a.contains(":")) port = Integer.parseInt(a.substring(a.indexOf(':') + 1)); } catch (Exception e) { }
                    JSONObject h = Net.hello(ip, port, 3000);
                    if (h == null) { js("ui.fail(" + q("Nothing answers at " + a + ".") + ")"); return; }
                    JSONObject p = new JSONObject().put("id", h.optString("id")).put("name", h.optString("name"))
                            .put("key", key.trim()).put("port", port).put("fp", "");
                    learn(p, h);
                    if (!Net.keyOk(Pcs.base(MainActivity.this, p), key.trim(), Pcs.pin(MainActivity.this, p))) { js("ui.fail(" + q("That key is wrong.") + ")"); return; }
                    showDeck(p);
                } catch (Exception e) {
                    js("ui.fail(" + q("Something went wrong.") + ")");
                }
            });
        }

        @JavascriptInterface
        public void forget() {
            JSONObject p = pc();
            if (p != null) Pcs.remove(MainActivity.this, p.optString("id"));
            showConnect();
        }

        /** the deck page got "wrong key": this phone was removed on the PC, so pair again */
        @JavascriptInterface
        public void badKey() { forget(); }

        @JavascriptInterface
        public void lost() { ui.post(MainActivity.this::recheck); }

        // ---- several PCs
        @JavascriptInterface
        public String pcs() {
            JSONArray a = Pcs.all(MainActivity.this), o = new JSONArray();
            JSONObject c = pc();
            for (int i = 0; i < a.length(); i++) {
                JSONObject p = a.optJSONObject(i);
                if (p == null) continue;
                try {
                    o.put(new JSONObject().put("id", p.optString("id")).put("name", p.optString("name"))
                            .put("current", c != null && c.optString("id").equals(p.optString("id")))
                            .put("secure", Pcs.tls(MainActivity.this, p)));
                } catch (Exception e) { }
            }
            return o.toString();
        }

        @JavascriptInterface
        public void switchTo(String id) {
            if (Pcs.get(MainActivity.this, id) == null) return;
            Pcs.setCur(MainActivity.this, id);
            adding = false;
            showConnect();
        }

        @JavascriptInterface
        public void addPc() { adding = true; showConnect(); }

        /** -1 asks; 0 or 1 sets. true = encrypted connection to PCs that have it */
        @JavascriptInterface
        public boolean secure(int set) {
            if (set >= 0 && (set == 1) != Pcs.secure(MainActivity.this)) {
                prefs.edit().putBoolean("secure", set == 1).apply();
                if (onDeck) { onDeck = false; base = null; find(true); }
            }
            return Pcs.secure(MainActivity.this);
        }

        // ---- wake the PC
        @JavascriptInterface
        public void wake() {
            JSONObject p = pc();
            if (p == null) return;
            bg.execute(() -> {
                int n = Net.wake(p.optJSONArray("wake"));
                js("ui.waking(" + (n > 0) + ")");
                if (n > 0) {
                    try { Thread.sleep(12000); } catch (InterruptedException e) { return; }
                    find(false);
                }
            });
        }

        // ---- fingerprint
        @JavascriptInterface
        public void auth(String id, String title) {
            ui.post(() -> authenticate(title == null || title.isEmpty() ? "Confirm" : title,
                    ok -> js("window.onAuth&&onAuth(" + q(id) + "," + ok + ")")));
        }

        @JavascriptInterface
        public boolean lockOn() { return prefs.getBoolean("lock", false); }

        @JavascriptInterface
        public void setLock(boolean on) { prefs.edit().putBoolean("lock", on).apply(); }

        // ---- notifications to the PC
        @JavascriptInterface
        public boolean notifAccess() { return notifAllowed(); }

        @JavascriptInterface
        public boolean notifOn() { return prefs.getBoolean("notif", false) && notifAllowed(); }

        @JavascriptInterface
        public void setNotif(boolean on) {
            prefs.edit().putBoolean("notif", on).apply();
            if (on && !notifAllowed()) ui.post(() -> {
                try { startActivity(new Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS)); } catch (Exception e) { }
            });
        }

        // ---- air mouse, app update
        @JavascriptInterface
        public void gyro(boolean on) { ui.post(() -> MainActivity.this.gyro(on)); }

        @JavascriptInterface
        public void flip(boolean on) { ui.post(() -> MainActivity.this.flip(on)); }

        @JavascriptInterface
        public void knock(boolean on, float thr, boolean test) { ui.post(() -> MainActivity.this.knock(on, thr, test)); }

        @JavascriptInterface
        public void light(boolean on) { ui.post(() -> MainActivity.this.light(on)); }

        @JavascriptInterface
        public boolean charging() { return MainActivity.this.charging(); }

        @JavascriptInterface
        public void power(boolean on) { ui.post(() -> MainActivity.this.power(on)); }

        @JavascriptInterface
        public void dial(boolean on) { ui.post(() -> MainActivity.this.dial(on)); }

        @JavascriptInterface
        public void awake(boolean on) { screenOn(on); }

        @JavascriptInterface
        public void prox(boolean on) { ui.post(() -> MainActivity.this.prox(on)); }

        /** the phone's copied text (the app is in front, so Android lets it read) */
        @JavascriptInterface
        public String clip() {
            return onUi(() -> {
                android.content.ClipboardManager cm = getSystemService(android.content.ClipboardManager.class);
                android.content.ClipData d = cm == null ? null : cm.getPrimaryClip();
                if (d == null || d.getItemCount() == 0) return "";
                CharSequence t = d.getItemAt(0).coerceToText(MainActivity.this);
                return t == null ? "" : t.toString();
            });
        }

        @JavascriptInterface
        public void setClip(String text) {
            ui.post(() -> {
                android.content.ClipboardManager cm = getSystemService(android.content.ClipboardManager.class);
                if (cm != null) cm.setPrimaryClip(android.content.ClipData.newPlainText("Phone Deck", text));
            });
        }

        /** "seconds|data:image/jpeg;base64,…" of the newest photo, "ask" while asking for the permission, or "" */
        @JavascriptInterface
        public String lastPhoto() { return MainActivity.this.lastPhoto(); }

        /** Behind-you alert: how many faces are in this small camera picture. Found on the phone; the picture goes nowhere. */
        @JavascriptInterface
        public int faces(String dataUrl) {
            try {
                byte[] b = android.util.Base64.decode(dataUrl.substring(dataUrl.indexOf(',') + 1), android.util.Base64.DEFAULT);
                android.graphics.BitmapFactory.Options o = new android.graphics.BitmapFactory.Options();
                o.inPreferredConfig = android.graphics.Bitmap.Config.RGB_565;   // the face finder only takes this kind
                android.graphics.Bitmap bm = android.graphics.BitmapFactory.decodeByteArray(b, 0, b.length, o);
                if (bm == null) return -1;
                int w = bm.getWidth() & ~1, h = bm.getHeight();
                if (w != bm.getWidth()) bm = android.graphics.Bitmap.createBitmap(bm, 0, 0, w, h);
                android.media.FaceDetector.Face[] f = new android.media.FaceDetector.Face[6];
                int n = new android.media.FaceDetector(w, h, f.length).findFaces(bm, f);
                bm.recycle();
                return n;
            } catch (Exception e) {
                return -1;
            }
        }

        /** App 3.0, posture nudge and fell-asleep pause: where each face is. "x,y,eyes,confidence;..." in picture pixels (x,y = between the eyes). */
        @JavascriptInterface
        public String faceBox(String dataUrl) {
            try {
                byte[] b = android.util.Base64.decode(dataUrl.substring(dataUrl.indexOf(',') + 1), android.util.Base64.DEFAULT);
                android.graphics.BitmapFactory.Options o = new android.graphics.BitmapFactory.Options();
                o.inPreferredConfig = android.graphics.Bitmap.Config.RGB_565;
                android.graphics.Bitmap bm = android.graphics.BitmapFactory.decodeByteArray(b, 0, b.length, o);
                if (bm == null) return "x";
                int w = bm.getWidth() & ~1, h = bm.getHeight();
                if (w != bm.getWidth()) bm = android.graphics.Bitmap.createBitmap(bm, 0, 0, w, h);
                android.media.FaceDetector.Face[] f = new android.media.FaceDetector.Face[6];
                int n = new android.media.FaceDetector(w, h, f.length).findFaces(bm, f);
                bm.recycle();
                StringBuilder s = new StringBuilder();
                android.graphics.PointF p = new android.graphics.PointF();
                for (int i = 0; i < n; i++) {
                    f[i].getMidPoint(p);
                    if (i > 0) s.append(';');
                    s.append(Math.round(p.x)).append(',').append(Math.round(p.y)).append(',').append(Math.round(f[i].eyesDistance())).append(',').append(String.format(java.util.Locale.US, "%.2f", f[i].confidence()));
                }
                return s.toString();
            } catch (Exception e) {
                return "x";
            }
        }

        @JavascriptInterface
        public void checkApp() { MainActivity.this.checkApp(); }

        @JavascriptInterface
        public void landscape() {
            prefs.edit().putBoolean("landscape", true).apply();
            ui.post(() -> setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE));
        }

        @JavascriptInterface
        public boolean toggleTurn() {
            boolean l = !prefs.getBoolean("landscape", true);
            prefs.edit().putBoolean("landscape", l).apply();
            ui.post(() -> setRequestedOrientation(l ? ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
                    : ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED));
            return l;
        }

        /** -1 asks; 0 or 1 sets. true = the volume buttons control the PC */
        @JavascriptInterface
        public boolean volumeKeys(int set) {
            if (set >= 0) prefs.edit().putBoolean("volKeys", set == 1).apply();
            return prefs.getBoolean("volKeys", true);
        }

        @JavascriptInterface
        public void download(String path) {
            if (path != null && path.startsWith("/dl/")) saveDownload(path);
        }
    }
}
