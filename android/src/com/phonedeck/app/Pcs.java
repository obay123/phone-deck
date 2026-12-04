package com.phonedeck.app;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONArray;
import org.json.JSONObject;

/**
 * The PCs this phone is paired with. Each: {id, name, key, ip, port, tls, fp, wake}.
 * key = this phone's own key for that PC, fp = the PC's certificate fingerprint (pinned).
 */
final class Pcs {
    private Pcs() { }

    static SharedPreferences prefs(Context c) {
        return c.getApplicationContext().getSharedPreferences("deck", Context.MODE_PRIVATE);
    }

    static synchronized JSONArray all(Context c) {
        SharedPreferences p = prefs(c);
        String s = p.getString("pcs", null);
        if (s == null) {   // app 1.x kept one PC in separate fields
            JSONArray a = new JSONArray();
            String id = p.getString("id", null), key = p.getString("key", null);
            if (id != null && key != null) {
                try {
                    int port = p.getInt("port", 8765);
                    a.put(new JSONObject().put("id", id).put("name", p.getString("name", "PC")).put("key", key)
                            .put("ip", p.getString("ip", "")).put("port", port).put("tls", port + 1).put("fp", ""));
                    p.edit().putString("cur", id).apply();
                } catch (Exception e) { }
            }
            p.edit().putString("pcs", a.toString()).remove("id").remove("key").remove("name").remove("ip").remove("port").apply();
            return a;
        }
        try { return new JSONArray(s); } catch (Exception e) { return new JSONArray(); }
    }

    static synchronized JSONObject get(Context c, String id) {
        JSONArray a = all(c);
        for (int i = 0; i < a.length(); i++) {
            JSONObject o = a.optJSONObject(i);
            if (o != null && o.optString("id").equals(id)) return o;
        }
        return null;
    }

    static JSONObject cur(Context c) {
        String id = prefs(c).getString("cur", null);
        JSONObject o = id == null ? null : get(c, id);
        if (o == null) {
            JSONArray a = all(c);
            if (a.length() > 0) { o = a.optJSONObject(0); setCur(c, o.optString("id")); }
        }
        return o;
    }

    static void setCur(Context c, String id) { prefs(c).edit().putString("cur", id).apply(); }

    static synchronized void put(Context c, JSONObject pc) {
        JSONArray a = all(c), b = new JSONArray();
        boolean done = false;
        for (int i = 0; i < a.length(); i++) {
            JSONObject o = a.optJSONObject(i);
            if (o == null) continue;
            if (o.optString("id").equals(pc.optString("id"))) { b.put(pc); done = true; } else b.put(o);
        }
        if (!done) b.put(pc);
        prefs(c).edit().putString("pcs", b.toString()).apply();
    }

    static synchronized void remove(Context c, String id) {
        JSONArray a = all(c), b = new JSONArray();
        for (int i = 0; i < a.length(); i++) {
            JSONObject o = a.optJSONObject(i);
            if (o != null && !o.optString("id").equals(id)) b.put(o);
        }
        SharedPreferences.Editor e = prefs(c).edit().putString("pcs", b.toString());
        if (id.equals(prefs(c).getString("cur", ""))) e.remove("cur");
        e.apply();
    }

    static boolean secure(Context c) { return prefs(c).getBoolean("secure", true); }

    /** true when this PC is reached over the encrypted port */
    static boolean tls(Context c, JSONObject pc) {
        return pc != null && secure(c) && !pc.optString("fp").isEmpty() && pc.optInt("tls") > 0;
    }

    static String base(Context c, JSONObject pc) {
        return tls(c, pc) ? "https://" + pc.optString("ip") + ":" + pc.optInt("tls")
                : "http://" + pc.optString("ip") + ":" + pc.optInt("port", 8765);
    }

    static String pin(Context c, JSONObject pc) { return tls(c, pc) ? pc.optString("fp") : null; }
}
