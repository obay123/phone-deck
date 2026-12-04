package com.phonedeck.app;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.HttpURLConnection;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.InterfaceAddress;
import java.net.NetworkInterface;
import java.net.Proxy;
import java.net.Socket;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.cert.CertificateException;
import java.security.cert.X509Certificate;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

import javax.net.ssl.HttpsURLConnection;
import javax.net.ssl.SSLContext;
import javax.net.ssl.TrustManager;
import javax.net.ssl.X509TrustManager;

/**
 * Finding the PC and talking to it. Everything here blocks: call it off the main thread.
 * Encrypted calls go to the PC's https port and only trust the one certificate the phone was paired with
 * (its SHA-256 "fingerprint"), so a stranger on the Wi-Fi can neither read nor fake them.
 */
final class Net {
    private Net() { }

    static String sha256(byte[] b) {
        try {
            StringBuilder s = new StringBuilder();
            for (byte x : MessageDigest.getInstance("SHA-256").digest(b)) s.append(String.format("%02x", x & 255));
            return s.toString();
        } catch (Exception e) {
            return "";
        }
    }

    /** Trusts only the certificate with this fingerprint. pin == null: trusts any, and remembers what it saw in seen[0]. */
    static final class Pin implements X509TrustManager {
        final String pin;
        final String[] seen;
        Pin(String pin, String[] seen) { this.pin = pin; this.seen = seen; }
        public void checkClientTrusted(X509Certificate[] c, String a) throws CertificateException { throw new CertificateException(); }
        public void checkServerTrusted(X509Certificate[] c, String a) throws CertificateException {
            if (c == null || c.length == 0) throw new CertificateException("no certificate");
            String fp = sha256(c[0].getEncoded());
            if (seen != null) seen[0] = fp;
            if (pin != null && !pin.equalsIgnoreCase(fp)) throw new CertificateException("not the paired PC");
        }
        public X509Certificate[] getAcceptedIssuers() { return new X509Certificate[0]; }
    }

    static HttpURLConnection open(String url, String pin, String[] seen) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection(Proxy.NO_PROXY);
        if (c instanceof HttpsURLConnection) {
            if (pin == null && seen == null) throw new Exception("no fingerprint");
            SSLContext ctx = SSLContext.getInstance("TLS");
            ctx.init(null, new TrustManager[]{new Pin(pin, seen)}, null);
            HttpsURLConnection h = (HttpsURLConnection) c;
            h.setSSLSocketFactory(ctx.getSocketFactory());
            h.setHostnameVerifier((host, s) -> true);   // the PC has no name; the pinned certificate is the check
        }
        return c;
    }

    static String call(String url, String method, String key, String body, int connectMs, int readMs) {
        return call(url, method, key, body, connectMs, readMs, null, null);
    }

    static String call(String url, String method, String key, String body, int connectMs, int readMs, String pin, String[] seen) {
        HttpURLConnection c = null;
        try {
            c = open(url, pin, seen);
            c.setConnectTimeout(connectMs);
            c.setReadTimeout(readMs);
            c.setRequestMethod(method);
            c.setUseCaches(false);
            if (key != null) c.setRequestProperty("X-Key", key);
            if (body != null) {
                byte[] b = body.getBytes(StandardCharsets.UTF_8);
                c.setDoOutput(true);
                c.setRequestProperty("Content-Type", "application/json");
                c.setFixedLengthStreamingMode(b.length);
                try (OutputStream o = c.getOutputStream()) { o.write(b); }
            }
            int code = c.getResponseCode();
            InputStream in = code < 400 ? c.getInputStream() : c.getErrorStream();
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            if (in != null) try (InputStream i = in) {
                byte[] buf = new byte[8192];
                for (int n; (n = i.read(buf)) > 0 && out.size() < 1_000_000; ) out.write(buf, 0, n);
            }
            return code + "\n" + out.toString("UTF-8");
        } catch (Exception e) {
            return null;
        } finally {
            if (c != null) c.disconnect();
        }
    }

    static JSONObject json(String r, boolean any) {
        if (r == null) return null;
        int nl = r.indexOf('\n');
        if (!any && !r.startsWith("200")) return null;
        try { return new JSONObject(r.substring(nl + 1)); } catch (Exception e) { return null; }
    }

    /** {app, id, name, ip, tls, fp, wake} when Phone Deck runs at ip:port, else null. Nothing secret in it. */
    static JSONObject hello(String ip, int port, int ms) {
        if (ip == null || ip.isEmpty()) return null;
        JSONObject o = json(call("http://" + ip + ":" + port + "/api/hello", "GET", null, null, ms, ms + 1000), false);
        if (o == null || !"phone-deck".equals(o.optString("app"))) return null;
        try { o.put("ip", ip); } catch (Exception e) { }
        return o;
    }

    /** The fingerprint of the certificate the PC shows on its https port, as this phone sees it. */
    static String peek(String ip, int tls) {
        String[] seen = {null};
        call("https://" + ip + ":" + tls + "/api/hello", "GET", null, null, 3000, 4000, null, seen);
        return seen[0];
    }

    /** Encrypted pairing: the request only goes to the certificate the phone saw (and made its code from). */
    static JSONObject pair(String ip, int tls, String fp, String body) {
        return json(call("https://" + ip + ":" + tls + "/api/pair", "POST", null, body, 4000, 75000, fp, null), true);
    }

    /** Old PCs without https */
    static JSONObject pairPlain(String base, String body) {
        return json(call(base + "/api/pair", "POST", null, body, 4000, 75000), true);
    }

    static boolean keyOk(String base, String key, String pin) {
        String r = call(base + "/api/apps", "GET", key, null, 3000, 5000, pin, null);
        return r != null && r.startsWith("200");
    }

    static String get(String url, String key, String pin) {
        return call(url, "GET", key, null, 3000, 8000, pin, null);
    }

    static void post(String url, String key, String body, String pin) {
        call(url, "POST", key, body, 2000, 4000, pin, null);
    }

    /** Wake-on-LAN: the magic packet (6 x FF, then the MAC 16 times) to the PC's network and to everyone. */
    static int wake(JSONArray list) {
        int sent = 0;
        try (DatagramSocket s = new DatagramSocket()) {
            s.setBroadcast(true);
            for (int i = 0; list != null && i < list.length(); i++) {
                JSONObject w = list.optJSONObject(i);
                if (w == null) continue;
                String[] hex = w.optString("mac").split("[:-]");
                if (hex.length != 6) continue;
                byte[] mac = new byte[6];
                for (int j = 0; j < 6; j++) mac[j] = (byte) Integer.parseInt(hex[j], 16);
                byte[] p = new byte[102];
                for (int j = 0; j < 6; j++) p[j] = (byte) 0xff;
                for (int j = 6; j < 102; j++) p[j] = mac[(j - 6) % 6];
                for (String to : new String[]{w.optString("bcast"), "255.255.255.255"}) {
                    if (to.isEmpty()) continue;
                    for (int port : new int[]{9, 7}) {
                        try { s.send(new DatagramPacket(p, p.length, InetAddress.getByName(to), port)); sent++; } catch (Exception e) { }
                    }
                }
            }
        } catch (Exception e) { }
        return sent;
    }

    /** Every IPv4 network the phone is on: Wi-Fi, its own hotspot, USB tethering. */
    static List<int[]> networks() {
        List<int[]> l = new ArrayList<>();
        try {
            for (NetworkInterface n : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                if (!n.isUp() || n.isLoopback()) continue;
                String nm = n.getName();
                if (nm.startsWith("rmnet") || nm.startsWith("ccmni") || nm.startsWith("dummy") || nm.startsWith("tun")) continue;  // mobile data, VPN
                for (InterfaceAddress a : n.getInterfaceAddresses()) {
                    InetAddress ip = a.getAddress();
                    if (!(ip instanceof Inet4Address) || !ip.isSiteLocalAddress()) continue;
                    byte[] b = ip.getAddress();
                    l.add(new int[]{b[0] & 255, b[1] & 255, b[2] & 255, b[3] & 255});
                }
            }
        } catch (Exception e) { }
        return l;
    }

    /** Looks at every address next to the phone. Stops early when the PC with that id answers. */
    static List<JSONObject> scan(int port, String wantId) {
        List<JSONObject> found = Collections.synchronizedList(new ArrayList<>());
        Set<String> ips = new LinkedHashSet<>();
        for (int[] me : networks())
            for (int i = 1; i < 255; i++)
                if (i != me[3]) ips.add(me[0] + "." + me[1] + "." + me[2] + "." + i);
        ExecutorService pool = Executors.newFixedThreadPool(64);
        for (String ip : ips) {
            pool.execute(() -> {
                if (wantId != null && !found.isEmpty()) return;
                try (Socket s = new Socket(Proxy.NO_PROXY)) {
                    s.connect(new InetSocketAddress(ip, port), 450);
                } catch (Exception e) {
                    return;
                }
                JSONObject o = hello(ip, port, 1500);
                if (o != null) found.add(o);
            });
        }
        pool.shutdown();
        try {
            long end = System.currentTimeMillis() + 9000;
            while (!pool.awaitTermination(150, TimeUnit.MILLISECONDS)) {
                if (System.currentTimeMillis() > end || (wantId != null && !found.isEmpty())) break;
            }
        } catch (InterruptedException e) { }
        pool.shutdownNow();
        synchronized (found) { return new ArrayList<>(found); }
    }
}
