package com.kawan.butterflyknife.core;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.Map;

/** Leitor de Wavefront OBJ. Devolve, por objeto, triangulos com 8 floats por vertice: posicao, normal, uv. */
public final class Obj {
    private Obj() {}

    private static final class Buf {
        float[] a = new float[4096]; int n;
        void add(float f) { if (n == a.length) a = Arrays.copyOf(a, n * 2); a[n++] = f; }
    }

    public static Map<String, float[]> load(InputStream in) throws IOException {
        Buf v = new Buf(), t = new Buf(), n = new Buf(), cur = null; Map<String, Buf> parts = new LinkedHashMap<String, Buf>();
        BufferedReader r = new BufferedReader(new InputStreamReader(in, "UTF-8"), 1 << 16);
        try {
            for (String l; (l = r.readLine()) != null;) {
                if (l.isEmpty() || l.charAt(0) == '#') continue;
                String[] p = l.trim().split("\\s+");
                if (p[0].equals("v")) for (int i = 1; i < 4; i++) v.add(Float.parseFloat(p[i]));
                else if (p[0].equals("vt")) for (int i = 1; i < 3; i++) t.add(Float.parseFloat(p[i]));
                else if (p[0].equals("vn")) for (int i = 1; i < 4; i++) n.add(Float.parseFloat(p[i]));
                else if (p[0].equals("o") || p[0].equals("g")) { cur = parts.get(p[1]); if (cur == null) parts.put(p[1], cur = new Buf()); }
                else if (p[0].equals("f")) {
                    if (cur == null) parts.put("mesh", cur = new Buf());
                    for (int i = 2; i < p.length - 1; i++) { vert(cur, p[1], v, t, n); vert(cur, p[i], v, t, n); vert(cur, p[i+1], v, t, n); }
                }
            }
        } finally { r.close(); }
        Map<String, float[]> out = new LinkedHashMap<String, float[]>();
        for (Map.Entry<String, Buf> e : parts.entrySet()) out.put(e.getKey(), Arrays.copyOf(e.getValue().a, e.getValue().n));
        return out;
    }

    private static void vert(Buf o, String ref, Buf v, Buf t, Buf n) {
        String[] i = ref.split("/"); int a = Integer.parseInt(i[0]) - 1, b = Integer.parseInt(i[1]) - 1, c = Integer.parseInt(i[2]) - 1;
        for (int k = 0; k < 3; k++) o.add(v.a[a*3+k]);
        for (int k = 0; k < 3; k++) o.add(n.a[c*3+k]);
        o.add(t.a[b*2]); o.add(1 - t.a[b*2+1]);
    }
}